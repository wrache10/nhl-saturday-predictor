
import streamlit as st
import pandas as pd
import json
from pathlib import Path
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
plt.rcParams.update({

    'figure.facecolor': '#0B1425',

    'axes.facecolor': '#17263B',

    'axes.edgecolor': '#475569',

    'axes.labelcolor': '#E2E8F0',

    'text.color': '#F1F5F9',

    'xtick.color': '#CBD5E1',

    'ytick.color': '#CBD5E1',

    'grid.color': '#334155',

    'legend.facecolor': '#17263B',

    'legend.edgecolor': '#334155',

    'font.size': 11

})
from predictions import refresh_predictions

# ----------------------------------------
# 1. Configure the website
# ----------------------------------------

st.set_page_config(
    page_title="NHL Saturday Predictor",
    page_icon="🏒",
    layout="wide",
    initial_sidebar_state="auto"
)

# Custom sports dashboard styling
st.markdown("""
<style>

    :root {
    color-scheme: dark;
}

    .stApp {
    color-scheme: dark;
    background-color: #0B1425;
    color: #F1F5F9;
}

    [data-testid="stMetric"] {
        background-color: #17263B;
        border: 1px solid #334155;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricValue"] {
        color: #7DD3FC;
        font-weight: 700;
    }

    h1 {
        font-weight: 800;
        letter-spacing: -1px;
    }

    h2, h3 {
        color: #E2E8F0;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }

    .stTabs [data-baseweb="tab"] {
        font-weight: 600;
        padding: 12px;
    }

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }

    .stButton > button {
    border-radius: 8px;
    font-weight: 600;
    }

</style>
""", unsafe_allow_html=True)

# ----------------------------------------
# 2. Import prediction data
# ----------------------------------------

BASE_DIR = Path(__file__).resolve().parent
TIME_ZONE = ZoneInfo("America/Denver")

# ----------------------------------------
# Automatically refresh outdated predictions
# ----------------------------------------

def check_for_updates():

    # Determine the upcoming Saturday
    today = datetime.now(TIME_ZONE)

    next_saturday = (
        today + timedelta(days=(5 - today.weekday()) % 7)
    ).date()

    predictions_path = BASE_DIR / 'upcoming_predictions.csv'

    # Check whether saved predictions exist
    if not predictions_path.exists():
        return True

    # Retrieve the date of the saved predictions
    saved_predictions = pd.read_csv(predictions_path)

    if saved_predictions.empty:
        return True

    saved_date = pd.to_datetime(
        saved_predictions['GameDate'].iloc[0]
    ).date()

    # Determine whether predictions are outdated
    return saved_date < next_saturday


# Automatically refresh if predictions are outdated
if check_for_updates():

    try:
        with st.spinner(
            'Generating predictions for the upcoming Saturday...'
        ):
            refresh_predictions()

        st.success('Predictions automatically updated!')

    except Exception as error:
        st.warning(f'Automatic refresh failed: {error}')

        if not (BASE_DIR / 'upcoming_predictions.csv').exists():
            st.stop()

# ----------------------------------------
# Prediction refresh controls
# ----------------------------------------

with st.sidebar:

    st.header('Prediction Controls')

    st.caption(
        'Retrieve the latest NHL data and '
        'generate updated predictions.'
    )

    if st.button(
        '🔄 Refresh Predictions',
        type='primary',
        use_container_width=True
    ):

        try:

            with st.spinner(
                'Retrieving NHL data and running the model. '
                'This may take a few minutes...'
            ):

                refresh_predictions()

            st.success(
                'Predictions successfully updated!'
            )

        except Exception as error:

            st.error(
                f'Unable to update predictions: {error}'
            )

            st.info(
                'Previously saved predictions will be displayed '
                'if the saved files are still available.'
            )

    st.divider()

    st.header('About This Project')

    st.markdown("""
    The NHL Saturday Predictor uses historical
    NHL game data and logistic regression to
    identify the five most promising picks
    for upcoming Saturday games.
    """)

    st.subheader('Predictive Factors')

    st.markdown("""
    - Season win percentage
    - Last 10 games win percentage
    - Head-to-head performance
    - Average goal differential
    """)

    st.divider()

    st.caption('ACC 525 | Group Project')

    st.caption('Developed by Peggy Fan and Rachel Whitehead')

    st.caption('Data source: NHL API')

predictions = pd.read_csv(
    BASE_DIR / 'upcoming_predictions.csv'
)

weekly_results = pd.read_csv(
    BASE_DIR / 'weekly_results.csv'
)

with open(BASE_DIR / 'performance_metrics.json', 'r') as file:
    metrics = json.load(file)

# Identify upcoming game date
game_date = pd.to_datetime(
    predictions['GameDate'].iloc[0]
)

# Sort predictions by rank
predictions = predictions.sort_values('Rank')

# ----------------------------------------
# 3. Create reusable functions
# ----------------------------------------

# NHL team abbreviations and full names
team_names = {
    'ANA': 'Anaheim Ducks',
    'BOS': 'Boston Bruins',
    'BUF': 'Buffalo Sabres',
    'CAR': 'Carolina Hurricanes',
    'CBJ': 'Columbus Blue Jackets',
    'CGY': 'Calgary Flames',
    'CHI': 'Chicago Blackhawks',
    'COL': 'Colorado Avalanche',
    'DAL': 'Dallas Stars',
    'DET': 'Detroit Red Wings',
    'EDM': 'Edmonton Oilers',
    'FLA': 'Florida Panthers',
    'LAK': 'Los Angeles Kings',
    'MIN': 'Minnesota Wild',
    'MTL': 'Montreal Canadiens',
    'NJD': 'New Jersey Devils',
    'NSH': 'Nashville Predators',
    'NYI': 'New York Islanders',
    'NYR': 'New York Rangers',
    'OTT': 'Ottawa Senators',
    'PHI': 'Philadelphia Flyers',
    'PIT': 'Pittsburgh Penguins',
    'SEA': 'Seattle Kraken',
    'SJS': 'San Jose Sharks',
    'STL': 'St. Louis Blues',
    'TBL': 'Tampa Bay Lightning',
    'TOR': 'Toronto Maple Leafs',
    'UTA': 'Utah Mammoth',
    'VAN': 'Vancouver Canucks',
    'VGK': 'Vegas Golden Knights',
    'WPG': 'Winnipeg Jets',
    'WSH': 'Washington Capitals'
}

# Function to retrieve full team names
def get_team_name(team):
    return team_names.get(team, team)


# Function to retrieve NHL team logos
def get_logo(team):

    return (
        f'https://assets.nhle.com/logos/nhl/svg/'
        f'{team}_dark.svg'
    )


# Function to display an individual matchup
def display_matchup(game):

    # Retrieve team information
    away_team = game['AwayTeam']
    home_team = game['HomeTeam']
    winner = game['PredictedWinner']

    away_prob = game['AwayWinProb']
    home_prob = game['HomeWinProb']

    with st.container(border=True):

        st.caption(f"RECOMMENDED PICK #{game['Rank']}")

        away_col, home_col = st.columns(2)

        # Display away team
        with away_col:

            st.image(get_logo(away_team), width=100)

            st.markdown(f"**{get_team_name(away_team)}**")

            st.caption('Away Team')

            st.metric(
                'Win Probability',
                f"{away_prob:.1%}"
            )

        # Display home team
        with home_col:

            st.image(get_logo(home_team), width=100)

            st.markdown(f"**{get_team_name(home_team)}**")

            st.caption('Home Team')

            st.metric(
                'Win Probability',
                f"{home_prob:.1%}"
            )

        # Assign colors based on predicted winner
        away_color = (
            'seagreen' if winner == away_team
            else 'slategray'
        )

        home_color = (
            'seagreen' if winner == home_team
            else 'slategray'
        )

        # Create a two-team probability bar
        st.markdown(
            f"""
            <div style="
                display: flex;
                height: 14px;
                border-radius: 8px;
                overflow: hidden;
            ">
                <div style="
                    width: {away_prob * 100}%;
                    background-color: {away_color};
                "></div>
                <div style="
                    width: {home_prob * 100}%;
                    background-color: {home_color};
                "></div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Display probability labels
        left, right = st.columns(2)

        left.caption(f"{away_team}: {away_prob:.1%}")
        right.caption(f"{home_team}: {home_prob:.1%}")

        # Display recommended winner
        st.success(
            f"Predicted Winner: {get_team_name(winner)} "
            f"({game['Confidence']:.1%})"
        )


# ----------------------------------------
# 4. Display website title
# ----------------------------------------

st.markdown("""
<p style="
    color: #7DD3FC;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
">
    HOCKEY ANALYTICS | PREDICTIVE MODELING
</p>
""", unsafe_allow_html=True)

st.title('🏒 NHL Saturday Predictor')

st.markdown(
    'Data-driven predictions. Smarter Saturday picks.'
)

st.caption(game_date.strftime('%A, %B %d, %Y'))

# Display when predictions were last generated
if metrics.get('last_updated'):
    last_updated = pd.to_datetime(
        metrics['last_updated'], utc=True
    ).tz_convert(TIME_ZONE)

    st.caption(
        f"Last updated: "
        f"{last_updated.strftime('%B %d, %Y at %I:%M %p %Z')}"
    )


# ----------------------------------------
# 5. Historical performance summary
# ----------------------------------------

st.subheader('Historical Model Performance')

col1, col2, col3 = st.columns(3)

col1.metric(
    'Overall Accuracy',
    f"{metrics['overall_accuracy']:.2%}"
)

col2.metric(
    'Top Five Accuracy',
    f"{metrics['top_five_accuracy']:.2%}"
)

col3.metric(
    'Average Correct Picks',
    f"{metrics['average_correct']:.2f} / 5"
)

st.divider()

# ----------------------------------------
# 6. Create navigation tabs
# ----------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    '🏆 Recommended Picks',
    '🏒 All Games',
    '📊 Historical Performance',
    '🔍 Matchup Analysis',
    '📅 Historical Explorer'
])

# ----------------------------------------
# 7. Recommended picks tab
# ----------------------------------------

with tab1:

    st.subheader('Top Five Recommended Picks')

    st.caption(
        'Ranked by the highest predicted winning probabilities.'
    )

    top_five = predictions.head(5)

    left_col, right_col = st.columns(2)

    for i, (_, game) in enumerate(top_five.iterrows()):

        if i % 2 == 0:

            with left_col:
                display_matchup(game)

        else:

            with right_col:
                display_matchup(game)

# ----------------------------------------
# 8. All games tab
# ----------------------------------------


# ----------------------------------------
# 8. All games tab
# ----------------------------------------

with tab2:

    st.subheader('All Upcoming Games')

    # Identify teams playing this Saturday
    playing_teams = sorted(
        set(predictions['HomeTeam']) |
        set(predictions['AwayTeam']),
        key=get_team_name
    )

    # Create a team selection dropdown
    selected_team = st.selectbox(
        'Filter by team',
        ['All Teams'] + playing_teams,
        format_func=get_team_name
    )

    # Filter predictions based on selected team
    if selected_team == 'All Teams':

        filtered_predictions = predictions.copy()

    else:

        filtered_predictions = predictions[
            (predictions['HomeTeam'] == selected_team) |
            (predictions['AwayTeam'] == selected_team)
        ].copy()

    display_columns = [
        'Rank',
        'AwayTeam',
        'HomeTeam',
        'PredictedWinner',
        'Confidence'
    ]

    all_games_display = filtered_predictions[
        display_columns
    ].copy()

    # Convert abbreviations to full team names
    for column in ['AwayTeam', 'HomeTeam', 'PredictedWinner']:

        all_games_display[column] = (
            all_games_display[column].apply(get_team_name)
        )

    # Convert confidence to percentage
    all_games_display['Confidence'] *= 100

    column_config = {
        'Rank': 'Rank',
        'AwayTeam': 'Away Team',
        'HomeTeam': 'Home Team',
        'PredictedWinner': 'Predicted Winner',
        'Confidence': st.column_config.NumberColumn(
            'Win Probability',
            format='%.1f%%'
        )
    }

    st.caption(f"Displaying {len(all_games_display)} games")

    st.dataframe(
        all_games_display,
        hide_index=True,
        column_config=column_config
    )

# ----------------------------------------
# 9. Historical performance tab
# ----------------------------------------

with tab3:

    st.subheader('Historical Model Performance')

    # ------------------------------------
    # Historical performance metrics
    # ------------------------------------

    col1, col2, col3 = st.columns(3)

    col1.metric(
        'Correct Top Five Picks',
        f"{weekly_results['CorrectPicks'].sum()} / "
        f"{weekly_results['TotalPicks'].sum()}"
    )

    col2.metric(
        'Weeks with 4+ Correct Picks',
        f"{(weekly_results['CorrectPicks'] >= 4).sum()} / "
        f"{len(weekly_results)}"
    )

    col3.metric(
        'Perfect Weeks',
        int((weekly_results['CorrectPicks'] == 5).sum())
    )

    st.divider()

    # ------------------------------------
    # Model accuracy comparison chart
    # ------------------------------------

    st.subheader('Model Accuracy Comparison')

    methods = [
        'Home Team Baseline',
        'All Predictions',
        'Top Five Picks'
    ]

    accuracies = [
        metrics['baseline_accuracy'] * 100,
        metrics['overall_accuracy'] * 100,
        metrics['top_five_accuracy'] * 100
    ]

    fig, ax = plt.subplots(figsize=(9, 4))

    bars = ax.bar(
        methods,
        accuracies,
        color=['gray', 'steelblue', 'seagreen']
    )

    ax.bar_label(
        bars,
        fmt='%.1f%%',
        padding=4
    )

    ax.axhline(
        y=50,
        linestyle='--',
        color='gray',
        label='Random Selection Baseline'
    )

    ax.set_ylabel('Accuracy (%)')
    ax.set_ylim(0, 100)
    ax.legend()

    fig.tight_layout()

    st.pyplot(fig)
    plt.close(fig)

    st.divider()

    # ------------------------------------
    # Weekly top five performance chart
    # ------------------------------------

    st.subheader('Weekly Top Five Performance')

    dates = pd.to_datetime(
        weekly_results['GameDate']
    ).dt.strftime('%b %d')

    correct = weekly_results['CorrectPicks']

    incorrect = (
        weekly_results['TotalPicks'] - correct
    )

    fig, ax = plt.subplots(figsize=(10, 4))

    ax.bar(
        dates,
        correct,
        color='seagreen',
        label='Correct Picks'
    )

    ax.bar(
        dates,
        incorrect,
        bottom=correct,
        color='lightcoral',
        label='Incorrect Picks'
    )

    ax.axhline(
        y=metrics['average_correct'],
        color='gray',
        linestyle='--',
        label='Average Correct Picks'
    )

    ax.set_ylabel('Number of Picks')
    ax.set_xlabel('Saturday')
    ax.set_yticks(range(6))
    ax.set_ylim(0, 5.5)
    ax.legend()

    ax.tick_params(axis='x', labelrotation=45)

    fig.tight_layout()

    st.pyplot(fig)
    plt.close(fig)

    st.divider()

    # ------------------------------------
    # Historical results table
    # ------------------------------------

    st.subheader('Weekly Prediction Results')

    st.dataframe(
        weekly_results,
        hide_index=True
    )

    # ------------------------------------
    # Model methodology explanation
    # ------------------------------------

    with st.expander('How does our prediction model work?'):

        st.markdown("""
        Our prediction model uses logistic regression
        to estimate the probability of each NHL team
        winning its upcoming game.

        The model considers four predictive factors:

        - Season win percentage
        - Win percentage over the last 10 games
        - Head-to-head performance over the last 5 meetings
        - Average goal differential

        The model is trained using the previous NHL
        regular season and evaluated using completed
        Saturday games from the current season.

        The five games with the highest predicted
        winning probabilities are selected as our
        recommended picks.

        Predictions are estimates and do not guarantee
        future game outcomes.
        """)

# ----------------------------------------
# 10. Detailed matchup analysis
# ----------------------------------------

with tab4:

    st.subheader('Detailed Matchup Analysis')

    st.caption(
        'Explore the underlying statistics '
        'used to generate each game prediction.'
    )

    # Create matchup names
    matchup_options = predictions.copy()

    matchup_options['MatchupName'] = (
        matchup_options['AwayTeam'].apply(get_team_name)
        + ' @ ' +
        matchup_options['HomeTeam'].apply(get_team_name)
    )

    # Allow the user to select a matchup
    selected_game = st.selectbox(
        'Select a matchup',
        matchup_options['MatchupName']
    )

    # Retrieve the selected game's data
    game = matchup_options[
        matchup_options['MatchupName'] == selected_game
    ].iloc[0]

    away_team = game['AwayTeam']
    home_team = game['HomeTeam']

        # Display the selected teams
    away_col, vs_col, home_col = st.columns([2, 1, 2])

    with away_col:

        st.image(get_logo(away_team), width=140)

        st.markdown(f"### {get_team_name(away_team)}")

        st.caption('Away Team')

        st.metric(
            'Predicted Win Probability',
            f"{game['AwayWinProb']:.1%}"
        )

    with vs_col:

        st.markdown('## VS')

    with home_col:

        st.image(get_logo(home_team), width=140)

        st.markdown(f"### {get_team_name(home_team)}")

        st.caption('Home Team')

        st.metric(
            'Predicted Win Probability',
            f"{game['HomeWinProb']:.1%}"
        )

    st.success(
        f"Predicted Winner: "
        f"{get_team_name(game['PredictedWinner'])} "
        f"({game['Confidence']:.1%})"
    )

    st.divider()

    st.subheader('Team Statistics Comparison')

    comparison = pd.DataFrame({

        'Predictive Factor': [
            'Season Win Percentage',
            'Last 10 Games Win Percentage',
            'Head-to-Head Win Percentage',
            'Average Goal Differential'
        ],

        get_team_name(away_team): [
            f"{game['AwayWinPct']:.1%}",
            f"{game['AwayRecentWinPct']:.1%}",
            f"{game['AwayH2HWinPct']:.1%}",
            f"{game['AwayAvgGoalDiff']:+.2f}"
        ],

        get_team_name(home_team): [
            f"{game['HomeWinPct']:.1%}",
            f"{game['HomeRecentWinPct']:.1%}",
            f"{game['HomeH2HWinPct']:.1%}",
            f"{game['HomeAvgGoalDiff']:+.2f}"
        ]

    })

    st.dataframe(
        comparison,
        hide_index=True,
        use_container_width=True
    )

    st.subheader('Win Percentage Comparison')

    categories = [
        'Season Win %',
        'Last 10 Games',
        'Head-to-Head'
    ]

    away_values = [
        game['AwayWinPct'] * 100,
        game['AwayRecentWinPct'] * 100,
        game['AwayH2HWinPct'] * 100
    ]

    home_values = [
        game['HomeWinPct'] * 100,
        game['HomeRecentWinPct'] * 100,
        game['HomeH2HWinPct'] * 100
    ]

    positions = range(len(categories))

    bar_width = 0.35

    fig, ax = plt.subplots(figsize=(10, 4))

    away_bars = ax.barh(
        [x - bar_width / 2 for x in positions],
        away_values,
        height=bar_width,
        color='steelblue',
        label=get_team_name(away_team)
    )

    home_bars = ax.barh(
        [x + bar_width / 2 for x in positions],
        home_values,
        height=bar_width,
        color='seagreen',
        label=get_team_name(home_team)
    )

    ax.bar_label(
        away_bars,
        fmt='%.1f%%',
        padding=3
    )

    ax.bar_label(
        home_bars,
        fmt='%.1f%%',
        padding=3
    )

    ax.set_yticks(list(positions))
    ax.set_yticklabels(categories)

    ax.set_xlim(0, 115)
    ax.set_xlabel('Win Percentage (%)')

    ax.invert_yaxis()
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.18))

    fig.tight_layout()

    st.pyplot(fig)

    plt.close(fig)

    st.subheader('Average Goal Differential')

    col1, col2 = st.columns(2)

    col1.metric(
        get_team_name(away_team),
        f"{game['AwayAvgGoalDiff']:+.2f}"
    )

    col2.metric(
        get_team_name(home_team),
        f"{game['HomeAvgGoalDiff']:+.2f}"
    )

    st.caption(
        'Average goals scored minus average goals '
        'allowed per game during the current season.'
    )

    st.divider()

    st.subheader('Matchup Insights')

    factors = {
        'Season win percentage': 'WinPct',
        'Recent performance': 'RecentWinPct',
        'Head-to-head performance': 'H2HWinPct',
        'Average goal differential': 'AvgGoalDiff'
    }

    home_advantages = 0
    away_advantages = 0
    tied_factors = 0

    for label, metric in factors.items():

        home_value = game[f'Home{metric}']
        away_value = game[f'Away{metric}']

        difference = abs(home_value - away_value)

        if metric == 'AvgGoalDiff':

            difference_text = f'{difference:.2f} goals'

        else:

            difference_text = (
                f'{difference * 100:.1f} percentage points'
            )

        if abs(home_value - away_value) < 0.000001:

            tied_factors += 1

            st.write(f'➖ **{label}:** Teams are evenly matched.')

        elif home_value > away_value:

            home_advantages += 1

            st.write(
                f'**{label}:** '
                f'{get_team_name(home_team)} '
                f'leads by {difference_text}.'
            )

        else:

            away_advantages += 1

            st.write(
                f'**{label}:** '
                f'{get_team_name(away_team)} '
                f'leads by {difference_text}.'
            )

    st.info(
        f"{get_team_name(home_team)} leads in "
        f"{home_advantages} of 4 predictive factors, "
        f"while {get_team_name(away_team)} leads in "
        f"{away_advantages}. "
        f"Tied factors: {tied_factors}."
    )

    st.caption(
        'The logistic regression model assigns different '
        'weights to each predictive factor. Leading in '
        'more factors does not necessarily mean a team '
        'has a higher predicted winning probability.'
    )

# ----------------------------------------
# 11. Historical prediction explorer
# ----------------------------------------

with tab5:

    st.subheader('Historical Prediction Explorer')

    st.caption(
        'Explore how the prediction model performed '
        'on previous Saturdays.'
    )

    historical_path = BASE_DIR / 'historical_predictions.csv'

    if not historical_path.exists():

        st.warning(
            'Historical predictions are not available yet. '
            'Please generate or refresh predictions.'
        )

    else:

        historical = pd.read_csv(historical_path)

        historical['GameDate'] = pd.to_datetime(
            historical['GameDate']
        )

                # Temporary diagnostic
        #st.write(
         #   "Latest historical matchup:",
          #  historical['GameDate'].max()
        #)

        #st.write(
         #   "Latest weekly result:",
          #  pd.to_datetime(weekly_results['GameDate']).max()
        #)

        # Identify available Saturdays
        available_dates = sorted(
            historical['GameDate'].unique(),
            reverse=True
        )

        # Allow the user to select a Saturday
        selected_date = st.selectbox(
            'Select a Saturday',
            available_dates,
            format_func=lambda date: pd.Timestamp(
                date
            ).strftime('%A, %B %d, %Y')
        )

        # Retrieve games from the selected Saturday
        selected_games = historical[
            historical['GameDate'] == selected_date
        ].copy()

        selected_games = selected_games.sort_values('Rank')

        selected_top_five = selected_games[
            selected_games['Rank'] <= 5
        ]

        # Calculate performance statistics
        correct_games = selected_games[
            'CorrectPrediction'
        ].sum()

        correct_top_five = selected_top_five[
            'CorrectPrediction'
        ].sum()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            'Overall Accuracy',
            f"{selected_games['CorrectPrediction'].mean():.1%}"
        )

        col2.metric(
            'Correct Predictions',
            f'{correct_games} / {len(selected_games)}'
        )

        col3.metric(
            'Correct Top Five Picks',
            f'{correct_top_five} / {len(selected_top_five)}'
        )

        st.divider()

        # Allow users to filter historical games
        top_five_only = st.checkbox(
            'Show recommended top five picks only',
            value=True
        )

        if top_five_only:

            displayed_games = selected_top_five.copy()

        else:

            displayed_games = selected_games.copy()

        # Display individual game results
        for _, game in displayed_games.iterrows():

            with st.container(border=True):

                away_col, result_col, home_col = st.columns(
                    [2, 3, 2]
                )

                with away_col:

                    st.image(
                        get_logo(game['AwayTeam']),
                        width=90
                    )

                    st.write(
                        get_team_name(game['AwayTeam'])
                    )

                    st.caption('Away Team')

                with home_col:

                    st.image(
                        get_logo(game['HomeTeam']),
                        width=90
                    )

                    st.write(
                        get_team_name(game['HomeTeam'])
                    )

                    st.caption('Home Team')

                with result_col:

                    if game['Rank'] <= 5:

                        st.caption(
                            f"RECOMMENDED PICK #{game['Rank']}"
                        )

                    st.write(
                        f"**Predicted:** "
                        f"{get_team_name(game['PredictedWinner'])}"
                    )

                    st.write(
                        f"**Probability:** "
                        f"{game['Confidence']:.1%}"
                    )

                    st.write(
                        f"**Actual Winner:** "
                        f"{get_team_name(game['ActualWinner'])}"
                    )

                    if game['CorrectPrediction'] == 1:

                        st.success('Correct Prediction')

                    else:

                        st.error('Incorrect Prediction')

        st.caption(
            'Historical predictions are reconstructed using '
            'the model and statistics available before each game.'
        )