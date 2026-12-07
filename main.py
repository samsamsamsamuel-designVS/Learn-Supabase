from pathlib import Path
import os
import uuid

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from supabase import create_client

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
st.set_page_config(page_title='Flappy Dash · Mega Bird', page_icon='🐤', layout='wide')
game = components.declare_component('mega_bird', path=str(ROOT / 'game_component'))
st.title('🐤 Flappy Dash — Mega Bird')
st.caption('Dodge pipes, grab power-ups, and climb the leaderboard.')

@st.cache_resource
def connect(url, key):
    return create_client(url, key)

url, key = os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_KEY')
if not url or not key:
    st.error('Add SUPABASE_URL and SUPABASE_KEY to the .env file beside main.py, then restart Streamlit.')
    st.stop()
client = connect(url, key)

if 'player' not in st.session_state:
    with st.form('join'):
        name = st.text_input('Your player name', max_chars=24, placeholder='Enter your name before playing')
        joined = st.form_submit_button('Let’s play!', type='primary')
    if joined:
        name = ' '.join(name.split())
        if not name:
            st.error('Please enter a player name.')
        else:
            st.session_state.player = name
            st.session_state.game_id = str(uuid.uuid4())
            st.session_state.saved_round = None
            st.session_state.personal_best = 0
            st.rerun()
    st.caption('Names are public. The same name shares one high score (case insensitive).')

with st.container():
    if 'player' in st.session_state:
        st.subheader(f"Playing as {st.session_state.player}")
        if st.button('Change player'):
            for field in ('player', 'game_id', 'saved_round', 'personal_best'):
                st.session_state.pop(field, None)
            st.rerun()
        result = game(best=st.session_state.personal_best, key=st.session_state.game_id, default=None)
        if isinstance(result, dict) and result.get('round_id') != st.session_state.saved_round:
            score = result.get('score')
            if type(score) is int and 0 <= score <= 1000000 and isinstance(result.get('round_id'), str):
                st.session_state.personal_best = max(st.session_state.personal_best, score)
                try:
                    client.rpc('submit_flappy_score', {'player_name': st.session_state.player, 'new_score': score}).execute()
                    st.session_state.saved_round = result['round_id']
                    st.success(f'Score {score} saved! Your highest score stays on the leaderboard.')
                except Exception:
                    st.warning('Score could not be saved. Check your connection and run leaderboard.sql in Supabase if you have not set it up yet.')
                    if st.button('Retry saving score'):
                        st.rerun()
    else:
        st.info('Enter your name above to unlock the game. Space, click, or tap to flap.')
st.divider()
with st.container():
    st.subheader('🏆 Leaderboard')
    st.button('Refresh leaderboard')
    try:
        rows = client.table('flappy_leaderboard').select('name,high_score').order('high_score', desc=True).order('name').limit(20).execute().data
        if rows:
            st.dataframe([{'Rank': i, 'Player': row['name'], 'Best score': row['high_score']} for i, row in enumerate(rows, 1)], hide_index=True, width='stretch')
        else:
            st.info('No scores yet. Be the first to play!')
    except Exception:
        st.info('Leaderboard setup needed: run leaderboard.sql in your Supabase SQL Editor, then refresh.')
        with st.expander('Show database setup SQL'):
            st.code((ROOT / 'leaderboard.sql').read_text(), language='sql')
    st.caption('Top 20 players · Best score per name · Scores update after game over')
