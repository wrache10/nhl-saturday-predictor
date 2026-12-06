
import pandas as pd
import numpy as np
import requests
import json
import statsmodels.api as sm
import time
from zoneinfo import ZoneInfo

from datetime import datetime as dt, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BASE_URL = 'https://api-web.nhle.com/v1/'
# Use Mountain Time for prediction updates
TIME_ZONE = ZoneInfo("America/Denver")

CACHE_DIR = BASE_DIR / 'nhl_cache'
CACHE_DIR.mkdir(exist_ok=True)

FEATURES = [
    'WinPctDiff',
    'RecentWinPctDiff',
    'H2HWinPctDiff',
    'AvgGoalDiffDiff'
]


# ----------------------------------------
# 1. Retrieve NHL API data
# ----------------------------------------

def get_data(endpoint):

    max_attempts = 5

    for attempt in range(max_attempts):

        # Pause between API requests
        time.sleep(1)

        response = requests.get(
            BASE_URL + endpoint,
            timeout=30
        )

        # Check whether we are being rate-limited
        if response.status_code == 429:

            if attempt == max_attempts - 1:
                response.raise_for_status()

            # Wait progressively longer before retrying
            wait_time = 15 * (2 ** attempt)

            # Respect the server's requested wait time
            retry_after = response.headers.get('Retry-After')

            if retry_after and retry_after.isdigit():
                wait_time = max(wait_time, int(retry_after))

            print(
                f"Rate limit reached. "
                f"Waiting {wait_time} seconds..."
            )

            time.sleep(wait_time)

            continue

        # Check for other HTTP errors
        response.raise_for_status()

        return response.json()

# Retrieve season data using local caching
def get_season_data(team, season, use_cache=False):

    # Identify the local cache file
    cache_file = CACHE_DIR / f'{team}_{season}.json'

    # Load previously saved data if available
    if use_cache and cache_file.exists():

        print(f'Loading cached data: {team} {season}')

        try:

            with open(cache_file, 'r') as file:
                data = json.load(file)

            if isinstance(data.get('games'), list):
                return data

        except (OSError, ValueError, AttributeError):

            print('Invalid cache file. Retrieving fresh data.')

    # Retrieve data from the NHL API
    print(f'Retrieving API data: {team} {season}')

    data = get_data(
        f'club-schedule-season/{team}/{season}'
    )

    # Confirm the response contains schedule data
    if not isinstance(data.get('games'), list):
        raise ValueError(f'Invalid schedule for {team} {season}')

    # Save completed-season data locally
    if use_cache:

        with open(cache_file, 'w') as file:

            json.dump(data, file)

    return data

# ----------------------------------------
# 2. Generate updated predictions
# ----------------------------------------

def refresh_predictions():

    # Identify the upcoming Saturday
    today = dt.now(TIME_ZONE)

    next_saturday = (
        today + timedelta(
            days=(5 - today.weekday()) % 7
        )
    ).date()

    # Identify the Saturday preceding the upcoming Saturday
    previous_saturday = next_saturday - timedelta(days=7)

    # Retrieve the previous Saturday's game schedule
    previous_schedule = get_data(f'schedule/{previous_saturday}')

    previous_games = [
        game
        for day in previous_schedule['gameWeek']
        if day['date'] == str(previous_saturday)
        for game in day['games']
        if game['gameType'] == 2
        ]

    # Check whether any games are still unfinished
    unfinished_games = [
        game for game in previous_games
        if game.get('gameState') not in ['OFF', 'FINAL']
        and game.get('gameScheduleState') != 'PPD'
        ]       

    # Prevent premature updates
    if unfinished_games:
        raise ValueError(
            f"{len(unfinished_games)} games from "
            f"{previous_saturday} have not finished yet. "
            "Predictions will update once all games are complete."
            )

    # Identify the current and previous seasons
    start_year = (
        today.year if today.month >= 7
        else today.year - 1
    )

    current_season = f'{start_year}{start_year + 1}'

    previous_season = f'{start_year - 1}{start_year}'

    # ------------------------------------
    # Retrieve NHL teams
    # ------------------------------------

    standings = get_data('standings/now')

    teams = [
        team['teamAbbrev']['default']
        for team in standings['standings']
    ]

    # ------------------------------------
    # Retrieve historical games
    # ------------------------------------

    season_rows = []

    for season in [previous_season, current_season]:

        for team in teams:

            data = get_season_data(
            team,
            season,
            use_cache=(season == previous_season)
            )

            for game in data['games']:

                game_date = dt.strptime(
                    game['gameDate'], '%Y-%m-%d'
                ).date()

                if (
                    game['gameType'] == 2
                    and game['gameState'] in ['OFF', 'FINAL']
                    and game_date < next_saturday
                ):

                    season_rows.append({
                        'GameID': game['id'],
                        'GameDate': game_date,
                        'Season': game['season'],
                        'HomeTeam': game['homeTeam']['abbrev'],
                        'AwayTeam': game['awayTeam']['abbrev'],
                        'HomeScore': game['homeTeam'].get('score'),
                        'AwayScore': game['awayTeam'].get('score')
                    })

    season_data = pd.DataFrame(season_rows)

    # ------------------------------------
    # Retrieve upcoming Saturday games
    # ------------------------------------

    schedule = get_data(
        f'schedule/{next_saturday}'
    )

    saturday_rows = []

    for day in schedule['gameWeek']:

        if day['date'] == str(next_saturday):

            for game in day['games']:

                if (
                    game['gameType'] == 2
                    and game.get('gameState') in ['FUT', 'PRE']
                ):

                    saturday_rows.append({
                        'GameID': game['id'],
                        'GameDate': day['date'],
                        'Season': game['season'],
                        'HomeTeam': game['homeTeam']['abbrev'],
                        'AwayTeam': game['awayTeam']['abbrev']
                    })

    sat_data = pd.DataFrame(saturday_rows)

    if season_data.empty:
        raise ValueError('No historical games were found.')

    if sat_data.empty:
        raise ValueError(
            f'No upcoming regular-season games found '
            f'for {next_saturday}.'
        )

    # ------------------------------------
    # Clean the data
    # ------------------------------------

    season_data = (
        season_data.dropna()
        .drop_duplicates(subset='GameID')
        .copy()
    )

    sat_data = (
        sat_data.dropna()
        .drop_duplicates(subset='GameID')
        .copy()
    )

    season_data['GameDate'] = pd.to_datetime(
        season_data['GameDate']
    )

    sat_data['GameDate'] = pd.to_datetime(
        sat_data['GameDate']
    )

    season_data['Season'] = season_data['Season'].astype(int)
    sat_data['Season'] = sat_data['Season'].astype(int)

    season_data = season_data.sort_values(
        ['GameDate', 'GameID']
    ).reset_index(drop=True)

    season_data['HomeWin'] = np.where(
        season_data['HomeScore'] > season_data['AwayScore'],
        1, 0
    )

    # ------------------------------------
    # Calculate historical predictive factors
    # ------------------------------------

    record = {}
    recent = {}
    h2h = {}
    goals = {}

    for i, row in season_data.iterrows():

        goal_diff = row['HomeScore'] - row['AwayScore']

        for side, opponent in [
            ('Home', 'Away'),
            ('Away', 'Home')
        ]:

            team = row[f'{side}Team']
            opposing_team = row[f'{opponent}Team']

            season_key = (row['Season'], team)
            h2h_key = (team, opposing_team)

            win = (
                row['HomeWin'] if side == 'Home'
                else 1 - row['HomeWin']
            )

            team_goal_diff = (
                goal_diff if side == 'Home'
                else -goal_diff
            )

            # Season win percentage
            wins, games = record.get(season_key, (0, 0))

            season_data.at[i, f'{side}WinPct'] = (
                wins / games if games else 0.5
            )

            record[season_key] = (
                wins + win, games + 1
            )

            # Recent win percentage
            previous = recent.get(team, [])

            season_data.at[i, f'{side}RecentWinPct'] = (
                sum(previous) / len(previous)
                if previous else 0.5
            )

            recent[team] = (previous + [win])[-10:]

            # Head-to-head win percentage
            previous = h2h.get(h2h_key, [])

            season_data.at[i, f'{side}H2HWinPct'] = (
                sum(previous) / len(previous)
                if previous else 0.5
            )

            h2h[h2h_key] = (previous + [win])[-5:]

            # Average goal differential
            total, games = goals.get(season_key, (0, 0))

            season_data.at[i, f'{side}AvgGoalDiff'] = (
                total / games if games else 0
            )

            goals[season_key] = (
                total + team_goal_diff, games + 1
            )

    # ------------------------------------
    # Calculate upcoming predictive factors
    # ------------------------------------

    for i, row in sat_data.iterrows():

        for side, opponent in [
            ('Home', 'Away'),
            ('Away', 'Home')
        ]:

            team = row[f'{side}Team']
            opposing_team = row[f'{opponent}Team']

            season_key = (row['Season'], team)
            h2h_key = (team, opposing_team)

            # Season win percentage
            wins, games = record.get(season_key, (0, 0))

            sat_data.at[i, f'{side}WinPct'] = (
                wins / games if games else 0.5
            )

            # Recent win percentage
            previous = recent.get(team, [])

            sat_data.at[i, f'{side}RecentWinPct'] = (
                sum(previous) / len(previous)
                if previous else 0.5
            )

            # Head-to-head win percentage
            previous = h2h.get(h2h_key, [])

            sat_data.at[i, f'{side}H2HWinPct'] = (
                sum(previous) / len(previous)
                if previous else 0.5
            )

            # Average goal differential
            total, games = goals.get(season_key, (0, 0))

            sat_data.at[i, f'{side}AvgGoalDiff'] = (
                total / games if games else 0
            )

    # ------------------------------------
    # Calculate differences between teams
    # ------------------------------------

    predictive_metrics = [
        'WinPct',
        'RecentWinPct',
        'H2HWinPct',
        'AvgGoalDiff'
    ]

    for data in [season_data, sat_data]:

        for metric in predictive_metrics:

            data[f'{metric}Diff'] = (
                data[f'Home{metric}'] -
                data[f'Away{metric}']
            )

    # ------------------------------------
    # Separate training and testing data
    # ------------------------------------

    train_data = season_data[
        season_data['Season'] == int(previous_season)
    ].copy()

    test_data = season_data[
        (season_data['Season'] == int(current_season)) &
        (season_data['GameDate'].dt.weekday == 5)
    ].copy()

    if train_data.empty or test_data.empty:

        raise ValueError(
            'Insufficient training or testing data.'
        )

    # ------------------------------------
    # Train the logistic regression model
    # ------------------------------------

    X_train = sm.add_constant(
        train_data[FEATURES],
        has_constant='add'
    )

    y_train = train_data['HomeWin']

    model = sm.Logit(
        y_train, X_train
    ).fit(disp=False)

    if not model.mle_retvals['converged']:
        raise ValueError('The regression did not converge.')

    # ------------------------------------
    # Generate winning probabilities
    # ------------------------------------

    def generate_predictions(data):

        X = sm.add_constant(
            data[FEATURES],
            has_constant='add'
        )

        data['HomeWinProb'] = model.predict(X)

        data['AwayWinProb'] = 1 - data['HomeWinProb']

        data['PredictedHomeWin'] = np.where(
            data['HomeWinProb'] >= 0.5, 1, 0
        )

        data['PredictedWinner'] = np.where(
            data['PredictedHomeWin'] == 1,
            data['HomeTeam'],
            data['AwayTeam']
        )

        data['Confidence'] = data[
            ['HomeWinProb', 'AwayWinProb']
        ].max(axis=1)

        return data

    test_data = generate_predictions(test_data)

    sat_data = generate_predictions(sat_data)

    # ------------------------------------
    # Evaluate historical predictions
    # ------------------------------------

    test_data['ActualWinner'] = np.where(
        test_data['HomeWin'] == 1,
        test_data['HomeTeam'],
        test_data['AwayTeam']
    )

    test_data['CorrectPrediction'] = np.where(
        test_data['PredictedWinner'] ==
        test_data['ActualWinner'],
        1, 0
    )

    accuracy = test_data['CorrectPrediction'].mean()

    baseline_accuracy = test_data['HomeWin'].mean()

    ranked_predictions = test_data.sort_values(
        ['GameDate', 'Confidence', 'GameID'],
        ascending=[True, False, True]
    )

    top_five = (
        ranked_predictions.groupby('GameDate')
        .head(5)
        .copy()
    )

    top_five_accuracy = (
        top_five['CorrectPrediction'].mean()
    )

    # ------------------------------------
    # Summarize weekly results
    # ------------------------------------

    weekly_results = top_five.groupby('GameDate').agg(
        CorrectPicks=('CorrectPrediction', 'sum'),
        TotalPicks=('CorrectPrediction', 'count')
    ).reset_index()

    weekly_results['Accuracy'] = (
        weekly_results['CorrectPicks'] /
        weekly_results['TotalPicks']
    )

    weekly_results['IncorrectPicks'] = (
        weekly_results['TotalPicks'] -
        weekly_results['CorrectPicks']
    )

    average_correct = (
        weekly_results['CorrectPicks'].mean()
    )

    # ------------------------------------
    # Rank upcoming predictions
    # ------------------------------------

    upcoming_predictions = sat_data.sort_values(
        ['Confidence', 'GameID'],
        ascending=[False, True]
    ).reset_index(drop=True)

    upcoming_predictions['Rank'] = (
        upcoming_predictions.index + 1
    )

    # ----------------------------------------
    # NEW: Prepare historical predictions
    # ----------------------------------------

    historical_predictions = ranked_predictions.copy()

    historical_predictions['Rank'] = (
        historical_predictions.groupby('GameDate')
        .cumcount() + 1
    )

    historical_predictions['TopFivePick'] = (
        historical_predictions['Rank'] <= 5
    )

    # ------------------------------------
    # Prepare performance metrics
    # ------------------------------------

    performance_metrics = {
        'overall_accuracy': float(accuracy),
        'top_five_accuracy': float(top_five_accuracy),
        'baseline_accuracy': float(baseline_accuracy),
        'average_correct': float(average_correct),
        'last_updated': dt.now(TIME_ZONE).isoformat(timespec='seconds')
    }

    # ------------------------------------
    # Export updated prediction data
    # ------------------------------------

    upcoming_predictions.to_csv(
        BASE_DIR / 'upcoming_predictions.csv',
        index=False
    )

    weekly_results.to_csv(
        BASE_DIR / 'weekly_results.csv',
        index=False
    )

    historical_predictions.to_csv(
        BASE_DIR / 'historical_predictions.csv',
        index=False
    )

    print(
        "Historical predictions saved through:",
        historical_predictions['GameDate'].max()
    )

    with open(
        BASE_DIR / 'performance_metrics.json', 'w'
    ) as file:

        json.dump(
            performance_metrics,
            file,
            indent=4
        )

    return upcoming_predictions, weekly_results, performance_metrics


# Run independently if this file is executed directly
if __name__ == '__main__':

    refresh_predictions()

    print('Predictions successfully updated!')