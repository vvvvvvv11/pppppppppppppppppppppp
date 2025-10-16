from flask import Flask, jsonify, request
import random
from datetime import datetime, timedelta
import json
import os
import time

app = Flask(__name__)

# Файл для сохранения данных
DATA_FILE = 'game_data.json'

# Загрузка данных из файла
def load_data():
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading data: {e}")
    return {
        'users_data': {}, 
        'game_history': [], 
        'case_history': [],
        'chat_messages': [],
        'events': []
    }

# Сохранение данных в файл
def save_data():
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'users_data': users_data,
                'game_history': game_history,
                'case_history': case_history,
                'chat_messages': chat_messages[-100:],
                'events': events
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

# Инициализация данных
data = load_data()
users_data = data.get('users_data', {})
game_history = data.get('game_history', [])
case_history = data.get('case_history', [])
chat_messages = data.get('chat_messages', [])
events = data.get('events', [])

# Данные кейсов
CASES_DATA = {
    'free': {
        'name': 'Бесплатный',
        'price': 0,
        'min_win': 10,
        'max_win': 50,
        'color': '#4CAF50',
        'emoji': '🎁'
    },
    'common': {
        'name': 'Обычный', 
        'price': 100,
        'min_win': 50,
        'max_win': 500,
        'color': '#2196F3',
        'emoji': '📦'
    },
    'rare': {
        'name': 'Редкий',
        'price': 500,
        'min_win': 200,
        'max_win': 2000,
        'color': '#9C27B0',
        'emoji': '💎'
    },
    'legendary': {
        'name': 'Легендарный',
        'price': 2000,
        'min_win': 1000,
        'max_win': 10000,
        'color': '#FFD700',
        'emoji': '🔥'
    }
}

# Скины для ракеты
ROCKET_SKINS = {
    'default': {'name': 'Стандартная', 'price': 0, 'emoji': '🚀'},
    'gold': {'name': 'Золотая', 'price': 5000, 'emoji': '🟡'},
    'fire': {'name': 'Огненная', 'price': 3000, 'emoji': '🔥'},
    'ice': {'name': 'Ледяная', 'price': 3000, 'emoji': '❄️'},
    'rainbow': {'name': 'Радужная', 'price': 10000, 'emoji': '🌈'},
    'alien': {'name': 'Пришелец', 'price': 8000, 'emoji': '👽'}
}

# Бустеры
BOOSTERS = {
    'double_xp': {'name': '2x Опыт', 'price': 500, 'duration': 3600, 'effect': 'double_xp'},
    'lucky_shot': {'name': 'Удача', 'price': 1000, 'duration': 1800, 'effect': 'better_odds'},
    'money_bag': {'name': 'Мешок денег', 'price': 2000, 'duration': 7200, 'effect': 'more_cash'}
}

# Достижения
ACHIEVEMENTS = {
    'first_win': {'name': 'Первая победа', 'reward': 100},
    'rich': {'name': 'Богач', 'reward': 500, 'condition': 'balance_10000'},
    'gambler': {'name': 'Азартный', 'reward': 300, 'condition': 'games_50'},
    'lucky': {'name': 'Везунчик', 'reward': 200, 'condition': 'win_streak_5'},
    'case_master': {'name': 'Мастер кейсов', 'reward': 400, 'condition': 'cases_20'}
}

def get_user_balance(user_id):
    if user_id not in users_data:
        users_data[user_id] = {
            'balance': 1000,
            'level': 1,
            'experience': 0,
            'created_at': datetime.now().isoformat(),
            'rocket_skin': 'default',
            'owned_skins': ['default'],
            'boosters': {},
            'achievements': [],
            'daily_bonus_claimed': None,
            'stats': {
                'games_played': 0,
                'games_won': 0,
                'total_winnings': 0,
                'biggest_win': 0,
                'current_streak': 0,
                'best_streak': 0,
                'cases_opened': 0
            }
        }
        save_data()
    return users_data[user_id]['balance']

def update_user_balance(user_id, amount):
    if user_id not in users_data:
        get_user_balance(user_id)
    users_data[user_id]['balance'] += amount
    if amount > 0:
        users_data[user_id]['stats']['total_winnings'] += amount
        if amount > users_data[user_id]['stats']['biggest_win']:
            users_data[user_id]['stats']['biggest_win'] = amount
    # Сохраняем после каждого изменения баланса
    save_data()

def add_experience(user_id, exp):
    if user_id not in users_data:
        get_user_balance(user_id)
    
    booster = users_data[user_id].get('boosters', {}).get('double_xp')
    if booster and booster['expires_at'] > datetime.now().isoformat():
        exp *= 2
    
    users_data[user_id]['experience'] += exp
    
    current_level = users_data[user_id]['level']
    exp_needed = current_level * 1000
    if users_data[user_id]['experience'] >= exp_needed:
        users_data[user_id]['level'] += 1
        users_data[user_id]['experience'] = 0
        update_user_balance(user_id, current_level * 500)
        save_data()

def check_achievements(user_id):
    user = users_data[user_id]
    new_achievements = []
    
    for achievement_id, achievement in ACHIEVEMENTS.items():
        if achievement_id in user.get('achievements', []):
            continue
            
        condition_met = False
        if achievement_id == 'first_win' and user['stats']['games_won'] >= 1:
            condition_met = True
        elif achievement_id == 'rich' and user['balance'] >= 10000:
            condition_met = True
        elif achievement_id == 'gambler' and user['stats']['games_played'] >= 50:
            condition_met = True
        elif achievement_id == 'lucky' and user['stats']['current_streak'] >= 5:
            condition_met = True
        elif achievement_id == 'case_master' and user['stats']['cases_opened'] >= 20:
            condition_met = True
            
        if condition_met:
            user['achievements'].append(achievement_id)
            update_user_balance(user_id, achievement['reward'])
            new_achievements.append(achievement_id)
    
    if new_achievements:
        save_data()
    return new_achievements

def add_chat_message(user_id, message):
    chat_messages.append({
        'user_id': user_id,
        'message': message,
        'timestamp': datetime.now().isoformat(),
        'user_balance': users_data.get(user_id, {}).get('balance', 0)
    })
    save_data()

# Основные маршруты
@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .balance-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.05) 100%);
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px; padding: 20px; margin: 20px 0;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3); position: relative; overflow: hidden;
            }
            .balance-amount {
                font-family: 'Orbitron', monospace; font-size: 2.2em; font-weight: 700;
                color: #64ffda; text-shadow: 0 0 20px rgba(100, 255, 218, 0.5); margin: 10px 0;
            }
            .game-stats { display: flex; justify-content: space-around; margin-top: 15px; font-size: 0.9em; }
            .stat-item { text-align: center; }
            .stat-value { font-family: 'Orbitron', monospace; font-weight: 600; color: #ffd166; font-size: 1.1em; }
            .rocket-container {
                position: relative; height: 280px; margin: 25px 0; overflow: hidden;
                background: linear-gradient(to bottom, rgba(12, 12, 43, 0.8) 0%, rgba(26, 26, 75, 0.6) 50%, rgba(45, 27, 105, 0.4) 100%);
                border-radius: 20px; border: 1px solid rgba(100, 255, 218, 0.3);
                box-shadow: inset 0 0 50px rgba(100, 255, 218, 0.1), 0 0 30px rgba(100, 255, 218, 0.2);
            }
            .rocket {
                position: absolute; bottom: 30px; left: 50%; transform: translateX(-50%);
                font-size: 4em; transition: transform 0.15s cubic-bezier(0.25, 0.46, 0.45, 0.94); z-index: 10;
                filter: drop-shadow(0 0 10px rgba(255, 215, 0, 0.6)) drop-shadow(0 0 20px rgba(255, 140, 0, 0.4)) drop-shadow(0 0 30px rgba(255, 0, 100, 0.3));
            }
            .rocket.floating { animation: cosmicFloat 4s ease-in-out infinite; }
            .flame {
                position: absolute; bottom: 5px; left: 50%; transform: translateX(-50%);
                font-size: 2.2em; opacity: 0; transition: opacity 0.3s; z-index: 5; filter: blur(1px);
            }
            .flame.active { opacity: 1; animation: cosmicFlame 0.3s ease-in-out infinite; }
            .explosion {
                position: absolute; left: 50%; transform: translateX(-50%); font-size: 6em;
                opacity: 0; z-index: 15; pointer-events: none; filter: blur(2px);
            }
            .explosion.active { animation: cosmicBoom 1.5s ease-out forwards; }
            .multiplier-display {
                position: absolute; top: 20px; left: 50%; transform: translateX(-50%);
                font-family: 'Orbitron', monospace; font-size: 2em; font-weight: 700;
                background: linear-gradient(135deg, rgba(255, 107, 107, 0.9), rgba(255, 142, 83, 0.9));
                padding: 12px 25px; border-radius: 30px; border: 2px solid rgba(255, 255, 255, 0.5);
                opacity: 0; transition: all 0.3s ease; z-index: 20;
                box-shadow: 0 0 30px rgba(255, 107, 107, 0.5); text-shadow: 0 2px 10px rgba(0, 0, 0, 0.5);
            }
            .multiplier-display.active { opacity: 1; animation: pulseGlow 1s ease-in-out infinite alternate; }
            .stars { position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; }
            .star { position: absolute; background: white; border-radius: 50%; animation: cosmicTwinkle 4s infinite; }
            .bet-controls { display: flex; justify-content: center; gap: 8px; margin: 20px 0; flex-wrap: wrap; }
            .bet-btn {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                border: 1px solid rgba(100, 255, 218, 0.3); padding: 12px 16px; border-radius: 12px;
                color: #64ffda; font-family: 'Orbitron', monospace; font-weight: 600; cursor: pointer;
                transition: all 0.3s ease; min-width: 70px; backdrop-filter: blur(10px);
            }
            .bet-btn:hover { background: rgba(100, 255, 218, 0.2); transform: translateY(-2px); box-shadow: 0 5px 15px rgba(100, 255, 218, 0.3); }
            .current-bet {
                font-family: 'Orbitron', monospace; font-size: 1.4em; font-weight: 600; margin: 15px 0;
                color: #ffd166; text-shadow: 0 0 10px rgba(255, 209, 102, 0.5);
            }
            .action-btn {
                background: linear-gradient(135deg, #ff6b6b, #ff8e53); border: none; padding: 18px 30px;
                border-radius: 15px; color: white; font-family: 'Orbitron', monospace; font-size: 1.1em;
                font-weight: 700; cursor: pointer; margin: 8px; min-width: 200px; transition: all 0.3s ease;
                text-transform: uppercase; letter-spacing: 1px; box-shadow: 0 5px 20px rgba(255, 107, 107, 0.4);
            }
            .action-btn:hover { transform: translateY(-3px); box-shadow: 0 8px 25px rgba(255, 107, 107, 0.6); }
            .cashout-btn { background: linear-gradient(135deg, #06d6a0, #118ab2); box-shadow: 0 5px 20px rgba(6, 214, 160, 0.4); }
            .cashout-btn:hover { box-shadow: 0 8px 25px rgba(6, 214, 160, 0.6); }
            .navigation { display: flex; justify-content: center; gap: 12px; margin-top: 25px; flex-wrap: wrap; }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            
            /* Стили для выбора скина */
            .skin-selector {
                position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                background: linear-gradient(135deg, rgba(12, 12, 43, 0.95), rgba(26, 26, 75, 0.9));
                backdrop-filter: blur(20px); padding: 25px; border-radius: 20px;
                border: 2px solid rgba(100, 255, 218, 0.5); z-index: 1000;
                box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5); max-width: 350px; width: 90%;
                display: none;
            }
            .skin-selector.active { display: block; }
            .skin-title {
                font-family: 'Orbitron', monospace; font-size: 1.5em; color: #64ffda;
                margin-bottom: 20px; text-align: center;
            }
            .skin-grid {
                display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;
                margin-bottom: 20px; max-height: 300px; overflow-y: auto;
            }
            .skin-item {
                background: rgba(255, 255, 255, 0.1); border: 2px solid rgba(255, 255, 255, 0.2);
                border-radius: 12px; padding: 15px; text-align: center; cursor: pointer;
                transition: all 0.3s ease; position: relative;
            }
            .skin-item:hover { transform: translateY(-3px); background: rgba(255, 255, 255, 0.15); }
            .skin-item.selected { border-color: #64ffda; background: rgba(100, 255, 218, 0.1); }
            .skin-item.owned { border-color: #ffd166; }
            .skin-item.not-owned { opacity: 0.6; }
            .skin-emoji { font-size: 2.5em; margin-bottom: 8px; }
            .skin-name { font-size: 0.9em; margin-bottom: 5px; color: #fff; }
            .skin-price { font-size: 0.8em; color: #ffd166; }
            .skin-badge {
                position: absolute; top: 5px; right: 5px; background: rgba(100, 255, 218, 0.3);
                color: #64ffda; padding: 2px 6px; border-radius: 8px; font-size: 0.7em;
            }
            .skin-actions {
                display: flex; gap: 10px; justify-content: center;
            }
            .skin-btn {
                background: linear-gradient(135deg, #ff6b6b, #ff8e53); border: none; padding: 10px 20px;
                border-radius: 8px; color: white; font-family: 'Rajdhani', sans-serif; font-weight: 600;
                cursor: pointer; transition: all 0.3s ease; flex: 1;
            }
            .skin-btn.apply { background: linear-gradient(135deg, #06d6a0, #118ab2); }
            .skin-btn.buy { background: linear-gradient(135deg, #ffd166, #ff8e53); }
            .skin-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(0,0,0,0.3); }
            
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
            @keyframes cosmicFloat {
                0%, 100% { transform: translateX(-50%) translateY(0px) rotate(0deg); }
                25% { transform: translateX(-50%) translateY(-8px) rotate(3deg); }
                50% { transform: translateX(-50%) translateY(-12px) rotate(0deg); }
                75% { transform: translateX(-50%) translateY(-8px) rotate(-3deg); }
            }
            @keyframes cosmicFlame {
                0%, 100% { transform: translateX(-50%) scale(1) rotate(0deg); opacity: 0.9; }
                50% { transform: translateX(-50%) scale(1.4) rotate(5deg); opacity: 1; }
            }
            @keyframes cosmicBoom {
                0% { transform: translateX(-50%) translateY(var(--boom-y)) scale(0.5); opacity: 1; filter: blur(0px); }
                50% { transform: translateX(-50%) translateY(var(--boom-y)) scale(2.2); opacity: 0.8; filter: blur(1px); }
                100% { transform: translateX(-50%) translateY(var(--boom-y)) scale(3); opacity: 0; filter: blur(3px); }
            }
            @keyframes cosmicTwinkle { 0%, 100% { opacity: 0.2; transform: scale(1); } 50% { opacity: 1; transform: scale(1.2); } }
            @keyframes pulseGlow {
                0% { box-shadow: 0 0 30px rgba(255, 107, 107, 0.5); transform: translateX(-50%) scale(1); }
                100% { box-shadow: 0 0 50px rgba(255, 107, 107, 0.8); transform: translateX(-50%) scale(1.05); }
            }
            .particle {
                position: absolute; pointer-events: none; border-radius: 50%;
                background: radial-gradient(circle, #ff6b6b, transparent); animation: particleFloat 2s ease-out forwards;
            }
            @keyframes particleFloat {
                0% { transform: translate(0, 0) scale(1); opacity: 1; }
                100% { transform: translate(var(--tx), var(--ty)) scale(0); opacity: 0; }
            }
            .balance-update {
                position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                background: linear-gradient(135deg, rgba(255,255,255,0.95), rgba(255,255,255,0.9));
                backdrop-filter: blur(20px); padding: 30px; border-radius: 20px; text-align: center;
                z-index: 1000; box-shadow: 0 20px 50px rgba(0,0,0,0.5); animation: balanceUpdate 2s ease-in-out;
            }
            @keyframes balanceUpdate {
                0% { transform: translate(-50%, -50%) scale(0); opacity: 0; }
                50% { transform: translate(-50%, -50%) scale(1.1); opacity: 1; }
                100% { transform: translate(-50%, -50%) scale(1); opacity: 1; }
            }
            .balance-change { font-family: 'Orbitron', monospace; font-size: 2.5em; font-weight: bold; margin: 10px 0; }
            .positive { color: #4CAF50; }
            .negative { color: #ff6b6b; }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">INTERGALACTIC FORTUNE</div>
            </div>
            <div class="balance-card">
                <div style="font-size: 1.1em; color: #a8dadc;">КОСМИЧЕСКИЙ БАЛАНС</div>
                <div class="balance-amount">₽<span id="balance">1000</span></div>
                <div class="game-stats">
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">УРОВЕНЬ</div>
                        <div class="stat-value" id="level">1</div>
                    </div>
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">ОПЫТ</div>
                        <div class="stat-value" id="experience">0</div>
                    </div>
                    <div class="stat-item">
                        <div style="color: #a8dadc; font-size: 0.9em;">СТРИК</div>
                        <div class="stat-value" id="streak">0</div>
                    </div>
                </div>
            </div>
            <div id="boostersInfo" style="display: none; background: rgba(255,215,0,0.2); padding: 10px; border-radius: 10px; margin: 10px 0;">
                <span id="boosterText"></span>
            </div>
            <div class="rocket-container">
                <div class="stars" id="stars"></div>
                <div class="multiplier-display" id="multiplierDisplay">1.00x</div>
                <div class="rocket floating" id="rocket">🚀</div>
                <div class="flame" id="flame">🔥</div>
                <div class="explosion" id="explosion">💥</div>
            </div>
            <div class="current-bet">СТАВКА: <span id="currentBet">0</span> ₽</div>
            <div class="bet-controls">
                <button class="bet-btn" onclick="setBet(50)">50</button>
                <button class="bet-btn" onclick="setBet(100)">100</button>
                <button class="bet-btn" onclick="setBet(200)">200</button>
                <button class="bet-btn" onclick="setBet(500)">500</button>
                <button class="bet-btn" onclick="setBet(1000)">1000</button>
            </div>
            <div>
                <button class="action-btn" onclick="placeBet()" id="betBtn">🚀 ЗАПУСТИТЬ РАКЕТУ</button>
                <button class="action-btn cashout-btn" onclick="cashOut()" id="cashoutBtn" style="display:none;">
                    💰 ЗАБРАТЬ <span id="winAmount">0</span> ₽
                </button>
            </div>
            <div class="navigation">
                <a href="/cases" class="nav-link">🎁 КЕЙСЫ</a>
                <a href="/shop" class="nav-link">🛍️ МАГАЗИН</a>
                <a href="/achievements" class="nav-link">⭐ ДОСТИЖЕНИЯ</a>
                <a href="/chat" class="nav-link">💬 ЧАТ</a>
                <a href="/stats" class="nav-link">📊 СТАТИСТИКА</a>
                <a href="/admin" class="nav-link">⚙️ АДМИН</a>
                <button class="nav-link" onclick="openSkinSelector()" style="background: rgba(100, 255, 218, 0.2);">🎨 СКИНЫ</button>
            </div>
        </div>

        <!-- Окно выбора скина -->
        <div class="skin-selector" id="skinSelector">
            <div class="skin-title">🎨 ВЫБОР СКИНА РАКЕТЫ</div>
            <div class="skin-grid" id="skinGrid"></div>
            <div class="skin-actions">
                <button class="skin-btn apply" onclick="applySkin()">ПРИМЕНИТЬ</button>
                <button class="skin-btn buy" onclick="buySkin()" id="buyBtn">КУПИТЬ</button>
                <button class="skin-btn" onclick="closeSkinSelector()">ЗАКРЫТЬ</button>
            </div>
        </div>

        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            
            let currentBet = 0;
            let gameActive = false;
            let currentMultiplier = 1.0;
            let gameInterval;
            let rocketElement = document.getElementById('rocket');
            let flameElement = document.getElementById('flame');
            let explosionElement = document.getElementById('explosion');
            let multiplierDisplay = document.getElementById('multiplierDisplay');
            let starsContainer = document.getElementById('stars');
            let currentSkin = 'default';
            let selectedSkin = 'default';
            let userSkins = ['default'];

            function createStars() {
                starsContainer.innerHTML = '';
                for (let i = 0; i < 25; i++) {
                    const star = document.createElement('div');
                    star.className = 'star';
                    star.style.width = Math.random() * 4 + 1 + 'px';
                    star.style.height = star.style.width;
                    star.style.left = Math.random() * 100 + '%';
                    star.style.top = Math.random() * 100 + '%';
                    star.style.animationDelay = Math.random() * 4 + 's';
                    star.style.opacity = Math.random() * 0.8 + 0.2;
                    starsContainer.appendChild(star);
                }
            }

            function createParticles(x, y, count = 15) {
                for (let i = 0; i < count; i++) {
                    const particle = document.createElement('div');
                    particle.className = 'particle';
                    particle.style.left = x + 'px';
                    particle.style.top = y + 'px';
                    particle.style.width = Math.random() * 8 + 4 + 'px';
                    particle.style.height = particle.style.width;
                    particle.style.setProperty('--tx', (Math.random() - 0.5) * 100 + 'px');
                    particle.style.setProperty('--ty', (Math.random() - 0.5) * 100 + 'px');
                    document.body.appendChild(particle);
                    setTimeout(() => particle.remove(), 2000);
                }
            }

            async function loadBalance() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    document.getElementById('balance').textContent = data.balance;
                    document.getElementById('level').textContent = data.level;
                    document.getElementById('experience').textContent = data.experience;
                    document.getElementById('streak').textContent = data.stats.current_streak;
                    
                    // Загружаем скины пользователя
                    currentSkin = data.rocket_skin;
                    userSkins = data.owned_skins || ['default'];
                    updateRocketSkin(currentSkin);
                    checkBoosters(data.boosters);
                } catch (error) {
                    console.error('Error:', error);
                }
            }

            function updateRocketSkin(skinId) {
                fetch('/api/shop/skins')
                    .then(response => response.json())
                    .then(skins => {
                        if (skins[skinId]) {
                            rocketElement.textContent = skins[skinId].emoji;
                            currentSkin = skinId;
                        }
                    })
                    .catch(error => console.error('Error loading skins:', error));
            }

            function checkBoosters(boosters) {
                const boostersInfo = document.getElementById('boostersInfo');
                const boosterText = document.getElementById('boosterText');
                let activeBoosters = [];
                for (const [boosterId, booster] of Object.entries(boosters || {})) {
                    if (new Date(booster.expires_at) > new Date()) {
                        const timeLeft = Math.round((new Date(booster.expires_at) - new Date()) / 1000 / 60);
                        activeBoosters.push(`${booster.name} (${timeLeft}м)`);
                    }
                }
                if (activeBoosters.length > 0) {
                    boosterText.textContent = 'Активные бустеры: ' + activeBoosters.join(', ');
                    boostersInfo.style.display = 'block';
                } else {
                    boostersInfo.style.display = 'none';
                }
            }

            function setBet(amount) {
                if (!gameActive) {
                    currentBet = amount;
                    document.getElementById('currentBet').textContent = amount;
                    updateWinAmount();
                    createParticles(event.clientX, event.clientY, 8);
                }
            }

            function updateWinAmount() {
                const winAmount = Math.floor(currentBet * currentMultiplier);
                document.getElementById('winAmount').textContent = winAmount;
            }

            function resetRocket() {
                rocketElement.className = 'rocket floating';
                flameElement.className = 'flame';
                explosionElement.className = 'explosion';
                multiplierDisplay.className = 'multiplier-display';
                currentMultiplier = 1.0;
                updateRocketPosition();
                updateWinAmount();
            }

            function startRocketFlight() {
                rocketElement.className = 'rocket';
                flameElement.className = 'flame active';
                multiplierDisplay.className = 'multiplier-display active';
            }

            function explodeRocket() {
                const rocketRect = rocketElement.getBoundingClientRect();
                const containerRect = rocketElement.parentElement.getBoundingClientRect();
                const explosionY = rocketRect.top - containerRect.top;
                explosionElement.style.setProperty('--boom-y', explosionY + 'px');
                explosionElement.className = 'explosion active';
                createParticles(rocketRect.left + rocketRect.width/2, rocketRect.top + rocketRect.height/2, 30);
                rocketElement.style.opacity = '0';
                setTimeout(() => {
                    resetRocket();
                    rocketElement.style.opacity = '1';
                }, 1500);
            }

            function cashOutRocket() {
                rocketElement.style.transition = 'transform 1.5s cubic-bezier(0.34, 1.56, 0.64, 1)';
                rocketElement.style.transform = 'translateX(-50%) translateY(0px)';
                flameElement.className = 'flame';
                multiplierDisplay.className = 'multiplier-display';
                createParticles(window.innerWidth/2, 200, 20);
                setTimeout(() => {
                    rocketElement.style.transition = '';
                    resetRocket();
                }, 1500);
            }

            function updateRocketPosition() {
                const maxHeight = 200;
                const progress = Math.min((currentMultiplier - 1) / 9, 1);
                const targetHeight = progress * maxHeight;
                rocketElement.style.transform = `translateX(-50%) translateY(-${targetHeight}px)`;
                multiplierDisplay.textContent = currentMultiplier.toFixed(2) + 'x';
                updateWinAmount();
            }

            async function placeBet() {
                if (currentBet <= 0) {
                    alert('Выберите ставку!');
                    return;
                }

                const userBalance = parseInt(document.getElementById('balance').textContent);
                if (currentBet > userBalance) {
                    alert('Недостаточно средств!');
                    return;
                }

                gameActive = true;
                currentMultiplier = 1.0;
                document.getElementById('betBtn').style.display = 'none';
                document.getElementById('cashoutBtn').style.display = 'block';

                resetRocket();
                setTimeout(() => {
                    startRocketFlight();
                    simulateGame();
                }, 300);
            }

            async function cashOut() {
                if (!gameActive) return;

                const winAmount = Math.floor(currentBet * currentMultiplier);
                const currentBalance = parseInt(document.getElementById('balance').textContent);
                const newBalance = currentBalance + winAmount;
                document.getElementById('balance').textContent = newBalance;
                showBalanceUpdate(winAmount);
                
                cashOutRocket();
                await saveGameResult('win', winAmount);
                
                gameActive = false;
                clearInterval(gameInterval);
                document.getElementById('betBtn').style.display = 'block';
                document.getElementById('cashoutBtn').style.display = 'none';
            }

            function simulateGame() {
                let crashPoint = (Math.random() * 8 + 1.5).toFixed(2);
                let speed = 0.02;
                
                gameInterval = setInterval(() => {
                    if (!gameActive) {
                        clearInterval(gameInterval);
                        return;
                    }

                    speed = Math.min(speed * 1.001, 0.06);
                    currentMultiplier += speed;
                    updateRocketPosition();

                    if (currentMultiplier >= crashPoint || Math.random() < 0.008) {
                        clearInterval(gameInterval);
                        gameActive = false;
                        setTimeout(() => explodeRocket(), 100);
                        setTimeout(() => {
                            saveGameResult('lose', -currentBet);
                            document.getElementById('betBtn').style.display = 'block';
                            document.getElementById('cashoutBtn').style.display = 'none';
                        }, 500);
                    }
                }, 50);
            }

            async function saveGameResult(result, amount) {
                try {
                    const response = await fetch('/api/game/result', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            user_id: userId,
                            bet_amount: currentBet,
                            result: result,
                            multiplier: currentMultiplier.toFixed(2),
                            win_amount: amount,
                            rocket_skin: currentSkin
                        })
                    });
                    const data = await response.json();
                    if (data.new_achievements && data.new_achievements.length > 0) {
                        showNewAchievements(data.new_achievements);
                    }
                    loadBalance();
                } catch (error) {
                    console.error('Error:', error);
                }
            }

            function showBalanceUpdate(amount) {
                const updateDiv = document.createElement('div');
                updateDiv.className = 'balance-update';
                updateDiv.innerHTML = `
                    <div style="font-size: 1.2em; margin-bottom: 10px; color: #333;">${amount > 0 ? '🎉 ПОБЕДА! 🎉' : '💥 ВЗРЫВ! 💥'}</div>
                    <div class="balance-change ${amount > 0 ? 'positive' : 'negative'}">${amount > 0 ? '+' : ''}${amount} ₽</div>
                    <div style="color: #666; font-size: 1.1em;">${amount > 0 ? 'Отличный результат!' : 'Повезет в следующий раз!'}</div>
                `;
                document.body.appendChild(updateDiv);
                setTimeout(() => {
                    updateDiv.remove();
                }, 2000);
            }

            function showNewAchievements(achievements) {
                achievements.forEach(achievement => {
                    setTimeout(() => {
                        const achievementDiv = document.createElement('div');
                        achievementDiv.className = 'balance-update';
                        achievementDiv.innerHTML = `
                            <div style="font-size: 1.2em; margin-bottom: 10px; color: #333;">🏆 ДОСТИЖЕНИЕ!</div>
                            <div style="color: #FFD700; font-size: 1.3em; font-weight: bold;">${achievement}</div>
                            <div style="color: #666; margin-top: 10px;">Разблокировано новое достижение!</div>
                        `;
                        document.body.appendChild(achievementDiv);
                        setTimeout(() => {
                            achievementDiv.remove();
                        }, 3000);
                    }, Math.random() * 1000 + 500);
                });
            }

            // Функции для работы со скинами
            async function openSkinSelector() {
                try {
                    const response = await fetch('/api/shop/skins');
                    const skins = await response.json();
                    const skinGrid = document.getElementById('skinGrid');
                    skinGrid.innerHTML = '';
                    
                    for (const [skinId, skin] of Object.entries(skins)) {
                        const isOwned = userSkins.includes(skinId);
                        const isSelected = currentSkin === skinId;
                        
                        const skinItem = document.createElement('div');
                        skinItem.className = `skin-item ${isOwned ? 'owned' : 'not-owned'} ${isSelected ? 'selected' : ''}`;
                        skinItem.onclick = () => selectSkin(skinId, skin, isOwned);
                        
                        skinItem.innerHTML = `
                            <div class="skin-emoji">${skin.emoji}</div>
                            <div class="skin-name">${skin.name}</div>
                            <div class="skin-price">${skin.price === 0 ? 'БЕСПЛАТНО' : skin.price + ' ₽'}</div>
                            ${isOwned ? '<div class="skin-badge">ВЛАДЕЮ</div>' : ''}
                            ${isSelected ? '<div class="skin-badge" style="background: rgba(100, 255, 218, 0.5);">ВЫБРАН</div>' : ''}
                        `;
                        
                        skinGrid.appendChild(skinItem);
                    }
                    
                    selectedSkin = currentSkin;
                    updateBuyButton();
                    document.getElementById('skinSelector').classList.add('active');
                } catch (error) {
                    console.error('Error loading skins:', error);
                }
            }

            function selectSkin(skinId, skin, isOwned) {
                selectedSkin = skinId;
                
                // Снимаем выделение со всех скинов
                document.querySelectorAll('.skin-item').forEach(item => {
                    item.classList.remove('selected');
                });
                
                // Выделяем выбранный скин
                event.currentTarget.classList.add('selected');
                updateBuyButton();
            }

            function updateBuyButton() {
                const buyBtn = document.getElementById('buyBtn');
                const isOwned = userSkins.includes(selectedSkin);
                
                if (isOwned) {
                    buyBtn.textContent = 'КУПЛЕНО';
                    buyBtn.disabled = true;
                    buyBtn.style.opacity = '0.6';
                } else {
                    buyBtn.textContent = 'КУПИТЬ';
                    buyBtn.disabled = false;
                    buyBtn.style.opacity = '1';
                }
            }

            function closeSkinSelector() {
                document.getElementById('skinSelector').classList.remove('active');
            }

            async function applySkin() {
                if (!userSkins.includes(selectedSkin)) {
                    alert('Сначала нужно купить этот скин!');
                    return;
                }
                
                try {
                    const response = await fetch('/api/user/' + userId + '/skin', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ skin_id: selectedSkin })
                    });
                    
                    const result = await response.json();
                    if (result.success) {
                        currentSkin = selectedSkin;
                        updateRocketSkin(currentSkin);
                        closeSkinSelector();
                        showSkinAppliedNotification();
                    } else {
                        alert(result.error || 'Ошибка при применении скина');
                    }
                } catch (error) {
                    console.error('Error applying skin:', error);
                    alert('Ошибка при применении скина');
                }
            }

            async function buySkin() {
                if (userSkins.includes(selectedSkin)) {
                    alert('У вас уже есть этот скин!');
                    return;
                }
                
                try {
                    const response = await fetch('/api/shop/purchase', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ 
                            user_id: userId, 
                            item_type: 'skin', 
                            item_id: selectedSkin 
                        })
                    });
                    
                    const result = await response.json();
                    if (result.success) {
                        userSkins.push(selectedSkin);
                        updateBuyButton();
                        loadBalance();
                        showSkinPurchasedNotification();
                    } else {
                        alert(result.error || 'Ошибка при покупке скина');
                    }
                } catch (error) {
                    console.error('Error buying skin:', error);
                    alert('Ошибка при покупке скина');
                }
            }

            function showSkinAppliedNotification() {
                const notification = document.createElement('div');
                notification.className = 'balance-update';
                notification.innerHTML = `
                    <div style="font-size: 3em;">🎨</div>
                    <div style="font-size: 1.2em; margin-bottom: 10px; color: #333;">СКИН ПРИМЕНЕН!</div>
                    <div style="color: #666;">Новый скин активирован для вашей ракеты</div>
                `;
                document.body.appendChild(notification);
                setTimeout(() => notification.remove(), 2000);
            }

            function showSkinPurchasedNotification() {
                const notification = document.createElement('div');
                notification.className = 'balance-update';
                notification.innerHTML = `
                    <div style="font-size: 3em;">🛍️</div>
                    <div style="font-size: 1.2em; margin-bottom: 10px; color: #333;">СКИН КУПЛЕН!</div>
                    <div style="color: #666;">Теперь вы можете применить его к ракете</div>
                `;
                document.body.appendChild(notification);
                setTimeout(() => notification.remove(), 2000);
            }

            createStars();
            loadBalance();
        </script>
    </body>
    </html>
    '''

@app.route('/cases')
def cases_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Кейсы - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .balance-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.05) 100%);
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px; padding: 20px; margin: 20px 0;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3); position: relative; overflow: hidden;
            }
            .balance-amount {
                font-family: 'Orbitron', monospace; font-size: 2.2em; font-weight: 700;
                color: #64ffda; text-shadow: 0 0 20px rgba(100, 255, 218, 0.5); margin: 10px 0;
            }
            .cases-grid { display: grid; gap: 15px; margin: 25px 0; }
            .case-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); border: 2px solid; border-radius: 20px; padding: 25px;
                cursor: pointer; transition: all 0.3s ease; position: relative; overflow: hidden;
            }
            .case-card:hover { transform: translateY(-5px); box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4); }
            .case-emoji { font-size: 4em; margin-bottom: 15px; filter: drop-shadow(0 0 10px currentColor); }
            .case-name { font-family: 'Orbitron', monospace; font-size: 1.3em; font-weight: 700; margin-bottom: 10px; }
            .case-price { font-size: 1.1em; color: #ffd166; margin-bottom: 10px; }
            .case-rewards { font-size: 0.9em; color: #a8dadc; opacity: 0.9; }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            .case-opening {
                position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                background: linear-gradient(135deg, rgba(12, 12, 43, 0.95), rgba(26, 26, 75, 0.9));
                backdrop-filter: blur(20px); padding: 30px; border-radius: 20px; text-align: center;
                z-index: 1000; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5); border: 2px solid rgba(100, 255, 218, 0.5);
                display: none;
            }
            .reward-emoji { font-size: 6em; margin: 20px 0; animation: rewardPulse 1s ease-in-out infinite alternate; }
            .reward-amount { font-family: 'Orbitron', monospace; font-size: 2.5em; font-weight: bold; margin: 10px 0; color: #ffd166; }
            @keyframes rewardPulse {
                0% { transform: scale(1); filter: drop-shadow(0 0 10px rgba(255, 215, 0, 0.5)); }
                100% { transform: scale(1.1); filter: drop-shadow(0 0 20px rgba(255, 215, 0, 0.8)); }
            }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">КОСМИЧЕСКИЕ КЕЙСЫ</div>
            </div>
            <div class="balance-card">
                <div style="font-size: 1.1em; color: #a8dadc;">КОСМИЧЕСКИЙ БАЛАНС</div>
                <div class="balance-amount">₽<span id="balance">1000</span></div>
            </div>
            <div class="cases-grid" id="casesGrid"></div>
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <div class="case-opening" id="caseOpening">
            <div style="font-size: 1.5em; color: #64ffda; margin-bottom: 20px;">🎉 ВЫ ВЫИГРАЛИ! 🎉</div>
            <div class="reward-emoji" id="rewardEmoji">🎁</div>
            <div class="reward-amount" id="rewardAmount">0 ₽</div>
            <div style="color: #a8dadc; margin: 20px 0; font-size: 1.1em;" id="rewardText">Поздравляем с выигрышем!</div>
            <button class="nav-link" onclick="closeCaseOpening()" style="background: rgba(100, 255, 218, 0.3);">ЗАКРЫТЬ</button>
        </div>
        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            async function loadBalance() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    document.getElementById('balance').textContent = data.balance;
                } catch (error) {
                    console.error('Error:', error);
                }
            }
            async function loadCases() {
                try {
                    const response = await fetch('/api/cases');
                    const cases = await response.json();
                    const grid = document.getElementById('casesGrid');
                    grid.innerHTML = '';
                    for (const [caseId, caseData] of Object.entries(cases)) {
                        const caseCard = document.createElement('div');
                        caseCard.className = 'case-card';
                        caseCard.style.borderColor = caseData.color;
                        caseCard.onclick = () => openCase(caseId);
                        caseCard.innerHTML = `
                            <div class="case-emoji">${caseData.emoji}</div>
                            <div class="case-name">${caseData.name}</div>
                            <div class="case-price">${caseData.price === 0 ? 'БЕСПЛАТНО' : caseData.price + ' ₽'}</div>
                            <div class="case-rewards">Выигрыш: ${caseData.min_win} - ${caseData.max_win} ₽</div>
                        `;
                        grid.appendChild(caseCard);
                    }
                } catch (error) {
                    console.error('Error loading cases:', error);
                }
            }
            async function openCase(caseId) {
                try {
                    const response = await fetch('/api/cases/open', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: userId, case_id: caseId })
                    });
                    const result = await response.json();
                    if (result.success) {
                        showCaseReward(result.reward, result.case_data);
                        loadBalance();
                    } else {
                        alert(result.error || 'Ошибка при открытии кейса');
                    }
                } catch (error) {
                    console.error('Error opening case:', error);
                    alert('Ошибка при открытии кейса');
                }
            }
            function showCaseReward(reward, caseData) {
                const opening = document.getElementById('caseOpening');
                const emoji = document.getElementById('rewardEmoji');
                const amount = document.getElementById('rewardAmount');
                const text = document.getElementById('rewardText');
                emoji.textContent = caseData.emoji;
                amount.textContent = reward + ' ₽';
                text.textContent = `Вы выиграли ${reward} ₽ из кейса "${caseData.name}"!`;
                opening.style.display = 'block';
            }
            function closeCaseOpening() {
                document.getElementById('caseOpening').style.display = 'none';
            }
            loadBalance();
            loadCases();
        </script>
    </body>
    </html>
    '''

@app.route('/chat')
def chat_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Чат - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .chat-container {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.05) 100%);
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px; padding: 20px; margin: 20px 0; height: 500px;
                display: flex; flex-direction: column; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
            }
            .messages { flex: 1; overflow-y: auto; margin-bottom: 15px; text-align: left; }
            .message { 
                background: rgba(255, 255, 255, 0.1); padding: 12px 15px; margin: 8px 0; border-radius: 15px;
                border: 1px solid rgba(255, 255, 255, 0.1); backdrop-filter: blur(5px);
            }
            .message-header { 
                display: flex; justify-content: space-between; font-size: 0.85em; 
                color: #a8dadc; margin-bottom: 5px; 
            }
            .user-balance { color: #ffd166; font-weight: 600; }
            .message-text { font-size: 1em; line-height: 1.4; }
            .chat-input { 
                display: flex; gap: 10px; 
            }
            .chat-input input {
                flex: 1; background: rgba(255, 255, 255, 0.1); border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 12px; padding: 12px 15px; color: white; font-size: 1em;
                backdrop-filter: blur(10px);
            }
            .chat-input input::placeholder { color: rgba(255, 255, 255, 0.6); }
            .chat-input button {
                background: linear-gradient(135deg, #ff6b6b, #ff8e53); border: none; padding: 12px 20px;
                border-radius: 12px; color: white; font-family: 'Orbitron', monospace; font-weight: 600;
                cursor: pointer; transition: all 0.3s ease; min-width: 80px;
            }
            .chat-input button:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(255, 107, 107, 0.4); }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">КОСМИЧЕСКИЙ ЧАТ</div>
            </div>
            <div class="chat-container">
                <div class="messages" id="messages"></div>
                <div class="chat-input">
                    <input type="text" id="messageInput" placeholder="Введите сообщение..." maxlength="200">
                    <button onclick="sendMessage()">📨</button>
                </div>
            </div>
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            async function loadMessages() {
                try {
                    const response = await fetch('/api/chat/messages');
                    const messages = await response.json();
                    const messagesDiv = document.getElementById('messages');
                    messagesDiv.innerHTML = '';
                    messages.forEach(msg => {
                        const messageDiv = document.createElement('div');
                        messageDiv.className = 'message';
                        messageDiv.innerHTML = `
                            <div class="message-header">
                                <span>Игрок ${msg.user_id.slice(-6)}</span>
                                <span class="user-balance">${msg.user_balance} ₽</span>
                            </div>
                            <div class="message-text">${msg.message}</div>
                        `;
                        messagesDiv.appendChild(messageDiv);
                    });
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                } catch (error) {
                    console.error('Error loading messages:', error);
                }
            }
            async function sendMessage() {
                const input = document.getElementById('messageInput');
                const message = input.value.trim();
                if (!message) return;
                try {
                    await fetch('/api/chat/send', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: userId, message: message })
                    });
                    input.value = '';
                    loadMessages();
                } catch (error) {
                    console.error('Error sending message:', error);
                }
            }
            document.getElementById('messageInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    sendMessage();
                }
            });
            loadMessages();
            setInterval(loadMessages, 3000);
        </script>
    </body>
    </html>
    '''

# Новые маршруты для добавления
@app.route('/shop')
def shop_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Магазин - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .balance-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0.05) 100%);
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px; padding: 20px; margin: 20px 0;
                box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3); position: relative; overflow: hidden;
            }
            .balance-amount {
                font-family: 'Orbitron', monospace; font-size: 2.2em; font-weight: 700;
                color: #64ffda; text-shadow: 0 0 20px rgba(100, 255, 218, 0.5); margin: 10px 0;
            }
            .shop-section { margin: 30px 0; }
            .section-title {
                font-family: 'Orbitron', monospace; font-size: 1.4em; color: #ffd166;
                margin-bottom: 20px; text-transform: uppercase; letter-spacing: 2px;
            }
            .items-grid { display: grid; gap: 15px; }
            .item-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); border: 2px solid rgba(255, 255, 255, 0.2);
                border-radius: 15px; padding: 20px; cursor: pointer; transition: all 0.3s ease;
                position: relative; overflow: hidden;
            }
            .item-card:hover { transform: translateY(-5px); box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3); }
            .item-emoji { font-size: 3em; margin-bottom: 10px; }
            .item-name { font-family: 'Orbitron', monospace; font-size: 1.2em; font-weight: 600; margin-bottom: 8px; }
            .item-price { font-size: 1.1em; color: #ffd166; margin-bottom: 10px; }
            .item-description { font-size: 0.9em; color: #a8dadc; opacity: 0.9; }
            .owned-badge {
                position: absolute; top: 10px; right: 10px; background: rgba(100, 255, 218, 0.3);
                color: #64ffda; padding: 4px 8px; border-radius: 10px; font-size: 0.8em;
                font-family: 'Orbitron', monospace;
            }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">КОСМИЧЕСКИЙ МАГАЗИН</div>
            </div>
            <div class="balance-card">
                <div style="font-size: 1.1em; color: #a8dadc;">КОСМИЧЕСКИЙ БАЛАНС</div>
                <div class="balance-amount">₽<span id="balance">1000</span></div>
            </div>
            
            <div class="shop-section">
                <div class="section-title">🚀 Скины для ракеты</div>
                <div class="items-grid" id="skinsGrid"></div>
            </div>
            
            <div class="shop-section">
                <div class="section-title">⚡ Бустеры</div>
                <div class="items-grid" id="boostersGrid"></div>
            </div>
            
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            async function loadBalance() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    document.getElementById('balance').textContent = data.balance;
                } catch (error) {
                    console.error('Error:', error);
                }
            }
            async function loadShopItems() {
                try {
                    // Загружаем скины
                    const skinsResponse = await fetch('/api/shop/skins');
                    const skins = await skinsResponse.json();
                    const skinsGrid = document.getElementById('skinsGrid');
                    skinsGrid.innerHTML = '';
                    for (const [skinId, skin] of Object.entries(skins)) {
                        const skinCard = document.createElement('div');
                        skinCard.className = 'item-card';
                        skinCard.onclick = () => purchaseItem('skin', skinId);
                        skinCard.innerHTML = `
                            <div class="item-emoji">${skin.emoji}</div>
                            <div class="item-name">${skin.name}</div>
                            <div class="item-price">${skin.price === 0 ? 'БЕСПЛАТНО' : skin.price + ' ₽'}</div>
                            <div class="item-description">Уникальный скин для вашей ракеты</div>
                        `;
                        skinsGrid.appendChild(skinCard);
                    }
                    // Загружаем бустеры
                    const boostersResponse = await fetch('/api/shop/boosters');
                    const boosters = await boostersResponse.json();
                    const boostersGrid = document.getElementById('boostersGrid');
                    boostersGrid.innerHTML = '';
                    for (const [boosterId, booster] of Object.entries(boosters)) {
                        const boosterCard = document.createElement('div');
                        boosterCard.className = 'item-card';
                        boosterCard.onclick = () => purchaseItem('booster', boosterId);
                        boosterCard.innerHTML = `
                            <div class="item-emoji">⚡</div>
                            <div class="item-name">${booster.name}</div>
                            <div class="item-price">${booster.price} ₽</div>
                            <div class="item-description">Длительность: ${Math.round(booster.duration/60)} минут</div>
                        `;
                        boostersGrid.appendChild(boosterCard);
                    }
                } catch (error) {
                    console.error('Error loading shop items:', error);
                }
            }
            async function purchaseItem(type, itemId) {
                try {
                    const response = await fetch('/api/shop/purchase', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: userId, item_type: type, item_id: itemId })
                    });
                    const result = await response.json();
                    if (result.success) {
                        alert(result.message || 'Покупка успешна!');
                        loadBalance();
                        loadShopItems();
                    } else {
                        alert(result.error || 'Ошибка при покупке');
                    }
                } catch (error) {
                    console.error('Error purchasing item:', error);
                    alert('Ошибка при покупке');
                }
            }
            loadBalance();
            loadShopItems();
        </script>
    </body>
    </html>
    '''

@app.route('/achievements')
def achievements_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Достижения - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .achievements-grid { display: grid; gap: 15px; margin: 25px 0; }
            .achievement-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); border: 2px solid rgba(255, 255, 255, 0.2);
                border-radius: 15px; padding: 20px; text-align: left; position: relative;
                transition: all 0.3s ease;
            }
            .achievement-card.unlocked { border-color: #ffd166; background: rgba(255, 215, 102, 0.1); }
            .achievement-emoji { font-size: 2.5em; margin-bottom: 10px; }
            .achievement-name { 
                font-family: 'Orbitron', monospace; font-size: 1.2em; font-weight: 600; 
                margin-bottom: 8px; color: #ffd166;
            }
            .achievement-description { font-size: 0.9em; color: #a8dadc; margin-bottom: 10px; }
            .achievement-reward { font-size: 0.9em; color: #64ffda; font-weight: 600; }
            .achievement-status {
                position: absolute; top: 15px; right: 15px; background: rgba(100, 255, 218, 0.3);
                color: #64ffda; padding: 4px 8px; border-radius: 10px; font-size: 0.8em;
                font-family: 'Orbitron', monospace;
            }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">КОСМИЧЕСКИЕ ДОСТИЖЕНИЯ</div>
            </div>
            <div class="achievements-grid" id="achievementsGrid"></div>
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            async function loadAchievements() {
                try {
                    const response = await fetch('/api/achievements/' + userId);
                    const data = await response.json();
                    const grid = document.getElementById('achievementsGrid');
                    grid.innerHTML = '';
                    for (const [achievementId, achievement] of Object.entries(data.achievements)) {
                        const isUnlocked = data.user_achievements.includes(achievementId);
                        const card = document.createElement('div');
                        card.className = `achievement-card ${isUnlocked ? 'unlocked' : ''}`;
                        card.innerHTML = `
                            <div class="achievement-emoji">${isUnlocked ? '🏆' : '🔒'}</div>
                            <div class="achievement-name">${achievement.name}</div>
                            <div class="achievement-description">${getAchievementDescription(achievementId)}</div>
                            <div class="achievement-reward">Награда: ${achievement.reward} ₽</div>
                            ${isUnlocked ? '<div class="achievement-status">РАЗБЛОКИРОВАНО</div>' : ''}
                        `;
                        grid.appendChild(card);
                    }
                } catch (error) {
                    console.error('Error loading achievements:', error);
                }
            }
            function getAchievementDescription(achievementId) {
                const descriptions = {
                    'first_win': 'Выиграйте первую игру',
                    'rich': 'Достигните баланса 10,000 ₽',
                    'gambler': 'Сыграйте 50 игр',
                    'lucky': 'Выиграйте 5 игр подряд',
                    'case_master': 'Откройте 20 кейсов'
                };
                return descriptions[achievementId] || 'Завершите задание для разблокировки';
            }
            loadAchievements();
        </script>
    </body>
    </html>
    '''

@app.route('/stats')
def stats_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Статистика - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .stats-grid { display: grid; gap: 15px; margin: 25px 0; }
            .stat-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 15px; padding: 20px; text-align: center;
            }
            .stat-value {
                font-family: 'Orbitron', monospace; font-size: 2em; font-weight: 700;
                color: #64ffda; margin: 10px 0;
            }
            .stat-label {
                font-size: 1em; color: #a8dadc; text-transform: uppercase;
                letter-spacing: 1px;
            }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">КОСМИЧЕСКАЯ СТАТИСТИКА</div>
            </div>
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-label">Всего игр</div>
                    <div class="stat-value" id="totalGames">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Побед</div>
                    <div class="stat-value" id="wins">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Процент побед</div>
                    <div class="stat-value" id="winRate">0%</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Максимальный выигрыш</div>
                    <div class="stat-value" id="biggestWin">0 ₽</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Текущая серия</div>
                    <div class="stat-value" id="currentStreak">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Лучшая серия</div>
                    <div class="stat-value" id="bestStreak">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Открыто кейсов</div>
                    <div class="stat-value" id="casesOpened">0</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Всего выиграно</div>
                    <div class="stat-value" id="totalWon">0 ₽</div>
                </div>
            </div>
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <script>
            let userId = localStorage.getItem('cosmicCrashUserId');
            if (!userId) {
                userId = 'user_' + Math.random().toString(36).substr(2, 9);
                localStorage.setItem('cosmicCrashUserId', userId);
            }
            async function loadStats() {
                try {
                    const response = await fetch('/api/user/' + userId);
                    const data = await response.json();
                    const stats = data.stats;
                    document.getElementById('totalGames').textContent = stats.games_played;
                    document.getElementById('wins').textContent = stats.games_won;
                    document.getElementById('winRate').textContent = stats.games_played > 0 ? 
                        Math.round((stats.games_won / stats.games_played) * 100) + '%' : '0%';
                    document.getElementById('biggestWin').textContent = stats.biggest_win + ' ₽';
                    document.getElementById('currentStreak').textContent = stats.current_streak;
                    document.getElementById('bestStreak').textContent = stats.best_streak;
                    document.getElementById('casesOpened').textContent = stats.cases_opened;
                    document.getElementById('totalWon').textContent = stats.total_winnings + ' ₽';
                } catch (error) {
                    console.error('Error loading stats:', error);
                }
            }
            loadStats();
        </script>
    </body>
    </html>
    '''

@app.route('/admin')
def admin_page():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Админ-панель - Cosmic Crash</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Rajdhani', sans-serif;
                background: linear-gradient(135deg, #0c0c2b 0%, #1a1a4b 50%, #2d1b69 100%);
                color: #ffffff; padding: 20px; text-align: center;
                overflow-x: hidden; min-height: 100vh; position: relative;
            }
            .cosmic-bg {
                position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                background: radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.3) 0%, transparent 50%),
                    radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.2) 0%, transparent 50%);
                z-index: -1; animation: cosmicShift 20s ease-in-out infinite;
            }
            .container { max-width: 430px; margin: 0 auto; position: relative; z-index: 1; }
            .header { margin-bottom: 25px; }
            .game-title {
                font-family: 'Orbitron', monospace; font-size: 2.8em; font-weight: 900;
                background: linear-gradient(45deg, #ff6b6b, #ff8e53, #ffd166, #06d6a0, #118ab2, #073b4c);
                background-size: 300% 300%; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                background-clip: text; animation: gradientShift 3s ease infinite;
                text-shadow: 0 0 30px rgba(255, 255, 255, 0.3); margin-bottom: 10px;
            }
            .subtitle {
                font-family: 'Orbitron', monospace; font-size: 1.1em; color: #64ffda;
                letter-spacing: 3px; text-transform: uppercase; margin-bottom: 20px;
            }
            .admin-section { 
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 15px; padding: 20px; margin: 20px 0; text-align: left;
            }
            .section-title {
                font-family: 'Orbitron', monospace; font-size: 1.3em; color: #ffd166;
                margin-bottom: 15px; text-align: center;
            }
            .admin-input {
                width: 100%; background: rgba(255, 255, 255, 0.1); border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 8px; padding: 10px; color: white; margin-bottom: 10px;
                font-family: 'Rajdhani', sans-serif;
            }
            .admin-input::placeholder { color: rgba(255, 255, 255, 0.6); }
            .admin-btn {
                background: linear-gradient(135deg, #ff6b6b, #ff8e53); border: none; padding: 12px 20px;
                border-radius: 8px; color: white; font-family: 'Orbitron', monospace; font-weight: 600;
                cursor: pointer; transition: all 0.3s ease; width: 100%; margin: 5px 0;
            }
            .admin-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(255, 107, 107, 0.4); }
            .admin-btn.secondary { background: linear-gradient(135deg, #06d6a0, #118ab2); }
            .stats-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 15px 0; }
            .stat-item { text-align: center; padding: 10px; background: rgba(255,255,255,0.1); border-radius: 8px; }
            .stat-value { font-family: 'Orbitron', monospace; font-size: 1.2em; color: #64ffda; }
            .stat-label { font-size: 0.8em; color: #a8dadc; }
            .nav-link {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.05));
                backdrop-filter: blur(10px); padding: 14px 24px; border-radius: 12px; color: #a8dadc;
                text-decoration: none; font-family: 'Rajdhani', sans-serif; font-weight: 600; font-size: 1em;
                transition: all 0.3s ease; border: 1px solid rgba(168, 218, 220, 0.3); margin: 5px; display: inline-block;
            }
            .nav-link:hover { background: rgba(168, 218, 220, 0.2); color: #ffffff; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(168, 218, 220, 0.3); }
            @keyframes cosmicShift { 0%, 100% { transform: scale(1) rotate(0deg); } 50% { transform: scale(1.05) rotate(0.5deg); } }
            @keyframes gradientShift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        </style>
    </head>
    <body>
        <div class="cosmic-bg"></div>
        <div class="container">
            <div class="header">
                <div class="game-title">COSMIC CRASH</div>
                <div class="subtitle">АДМИН-ПАНЕЛЬ</div>
            </div>
            
            <div class="admin-section">
                <div class="section-title">📊 Общая статистика</div>
                <div class="stats-grid">
                    <div class="stat-item">
                        <div class="stat-value" id="totalUsers">0</div>
                        <div class="stat-label">Игроков</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="totalGames">0</div>
                        <div class="stat-label">Игр</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="totalProfit">0 ₽</div>
                        <div class="stat-label">Прибыль</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value" id="onlineUsers">0</div>
                        <div class="stat-label">Онлайн</div>
                    </div>
                </div>
            </div>
            
            <div class="admin-section">
                <div class="section-title">👤 Управление пользователем</div>
                <input type="text" class="admin-input" id="userIdInput" placeholder="ID пользователя">
                <input type="number" class="admin-input" id="balanceInput" placeholder="Сумма баланса">
                <button class="admin-btn" onclick="setUserBalance()">Установить баланс</button>
                <button class="admin-btn secondary" onclick="addUserBalance()">Добавить баланс</button>
            </div>
            
            <div class="admin-section">
                <div class="section-title">🎮 Управление игрой</div>
                <button class="admin-btn" onclick="resetAllData()">Сбросить все данные</button>
                <button class="admin-btn secondary" onclick="exportData()">Экспорт данных</button>
            </div>
            
            <a href="/" class="nav-link">🚀 НАЗАД К ИГРЕ</a>
        </div>
        <script>
            async function loadAdminStats() {
                try {
                    const response = await fetch('/api/admin/stats');
                    const data = await response.json();
                    document.getElementById('totalUsers').textContent = data.total_users;
                    document.getElementById('totalGames').textContent = data.total_games;
                    document.getElementById('totalProfit').textContent = data.total_profit + ' ₽';
                    document.getElementById('onlineUsers').textContent = data.online_users;
                } catch (error) {
                    console.error('Error loading admin stats:', error);
                }
            }
            async function setUserBalance() {
                const userId = document.getElementById('userIdInput').value;
                const balance = parseInt(document.getElementById('balanceInput').value);
                if (!userId || isNaN(balance)) {
                    alert('Введите ID пользователя и сумму');
                    return;
                }
                try {
                    const response = await fetch('/api/admin/set_balance', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: userId, balance: balance })
                    });
                    const result = await response.json();
                    if (result.success) {
                        alert('Баланс успешно установлен');
                    } else {
                        alert(result.error || 'Ошибка');
                    }
                } catch (error) {
                    console.error('Error setting balance:', error);
                    alert('Ошибка при установке баланса');
                }
            }
            async function addUserBalance() {
                const userId = document.getElementById('userIdInput').value;
                const balance = parseInt(document.getElementById('balanceInput').value);
                if (!userId || isNaN(balance)) {
                    alert('Введите ID пользователя и сумму');
                    return;
                }
                try {
                    const response = await fetch('/api/admin/add_balance', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ user_id: userId, amount: balance })
                    });
                    const result = await response.json();
                    if (result.success) {
                        alert('Баланс успешно добавлен');
                    } else {
                        alert(result.error || 'Ошибка');
                    }
                } catch (error) {
                    console.error('Error adding balance:', error);
                    alert('Ошибка при добавлении баланса');
                }
            }
            async function resetAllData() {
                if (!confirm('ВНИМАНИЕ! Это действие полностью сбросит все данные игры. Продолжить?')) {
                    return;
                }
                try {
                    const response = await fetch('/api/admin/reset', { method: 'POST' });
                    const result = await response.json();
                    if (result.success) {
                        alert('Все данные сброшены');
                        loadAdminStats();
                    } else {
                        alert(result.error || 'Ошибка');
                    }
                } catch (error) {
                    console.error('Error resetting data:', error);
                    alert('Ошибка при сбросе данных');
                }
            }
            async function exportData() {
                try {
                    const response = await fetch('/api/admin/export');
                    const data = await response.json();
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = 'cosmic_crash_data.json';
                    a.click();
                    URL.revokeObjectURL(url);
                } catch (error) {
                    console.error('Error exporting data:', error);
                    alert('Ошибка при экспорте данных');
                }
            }
            loadAdminStats();
        </script>
    </body>
    </html>
    '''

# API маршруты
@app.route('/api/user/<user_id>')
def get_user_data(user_id):
    balance = get_user_balance(user_id)
    user_data = users_data.get(user_id, {})
    return jsonify({
        'balance': balance,
        'level': user_data.get('level', 1),
        'experience': user_data.get('experience', 0),
        'rocket_skin': user_data.get('rocket_skin', 'default'),
        'owned_skins': user_data.get('owned_skins', ['default']),
        'boosters': user_data.get('boosters', {}),
        'achievements': user_data.get('achievements', []),
        'stats': user_data.get('stats', {
            'games_played': 0,
            'games_won': 0,
            'total_winnings': 0,
            'biggest_win': 0,
            'current_streak': 0,
            'best_streak': 0,
            'cases_opened': 0
        })
    })

@app.route('/api/user/<user_id>/skin', methods=['POST'])
def set_user_skin(user_id):
    data = request.get_json()
    skin_id = data.get('skin_id')
    
    if user_id not in users_data:
        get_user_balance(user_id)
    
    if skin_id not in ROCKET_SKINS:
        return jsonify({'success': False, 'error': 'Скин не найден'})
    
    if skin_id not in users_data[user_id].get('owned_skins', ['default']):
        return jsonify({'success': False, 'error': 'У вас нет этого скина'})
    
    users_data[user_id]['rocket_skin'] = skin_id
    save_data()
    
    return jsonify({'success': True, 'message': f'Скин "{ROCKET_SKINS[skin_id]["name"]}" применен!'})

@app.route('/api/game/result', methods=['POST'])
def game_result():
    data = request.get_json()
    user_id = data.get('user_id')
    bet_amount = data.get('bet_amount', 0)
    result = data.get('result')
    multiplier = data.get('multiplier', 1.0)
    win_amount = data.get('win_amount', 0)
    rocket_skin = data.get('rocket_skin', 'default')
    
    if user_id not in users_data:
        get_user_balance(user_id)
    
    user_data = users_data[user_id]
    user_data['stats']['games_played'] += 1
    
    if result == 'win':
        user_data['stats']['games_won'] += 1
        user_data['stats']['current_streak'] += 1
        if user_data['stats']['current_streak'] > user_data['stats']['best_streak']:
            user_data['stats']['best_streak'] = user_data['stats']['current_streak']
        update_user_balance(user_id, win_amount)
        add_experience(user_id, int(win_amount * 0.1))
    else:
        user_data['stats']['current_streak'] = 0
        update_user_balance(user_id, -bet_amount)
        add_experience(user_id, int(bet_amount * 0.05))
    
    game_history.append({
        'user_id': user_id,
        'bet_amount': bet_amount,
        'result': result,
        'multiplier': multiplier,
        'win_amount': win_amount,
        'timestamp': datetime.now().isoformat(),
        'rocket_skin': rocket_skin
    })
    
    new_achievements = check_achievements(user_id)
    save_data()
    
    return jsonify({
        'success': True,
        'new_balance': users_data[user_id]['balance'],
        'new_achievements': new_achievements
    })

@app.route('/api/cases')
def get_cases():
    return jsonify(CASES_DATA)

@app.route('/api/cases/open', methods=['POST'])
def open_case():
    data = request.get_json()
    user_id = data.get('user_id')
    case_id = data.get('case_id')
    
    if case_id not in CASES_DATA:
        return jsonify({'success': False, 'error': 'Кейс не найден'})
    
    case_data = CASES_DATA[case_id]
    user_balance = get_user_balance(user_id)
    
    if user_balance < case_data['price']:
        return jsonify({'success': False, 'error': 'Недостаточно средств'})
    
    reward = random.randint(case_data['min_win'], case_data['max_win'])
    update_user_balance(user_id, reward - case_data['price'])
    
    if user_id in users_data:
        users_data[user_id]['stats']['cases_opened'] += 1
    
    case_history.append({
        'user_id': user_id,
        'case_id': case_id,
        'reward': reward,
        'timestamp': datetime.now().isoformat()
    })
    
    new_achievements = check_achievements(user_id)
    save_data()
    
    return jsonify({
        'success': True,
        'reward': reward,
        'case_data': case_data,
        'new_balance': users_data[user_id]['balance'],
        'new_achievements': new_achievements
    })

@app.route('/api/chat/messages')
def get_chat_messages():
    return jsonify(chat_messages[-50:])

@app.route('/api/chat/send', methods=['POST'])
def send_chat_message():
    data = request.get_json()
    user_id = data.get('user_id')
    message = data.get('message', '').strip()
    
    if not message or len(message) > 200:
        return jsonify({'success': False, 'error': 'Недопустимое сообщение'})
    
    add_chat_message(user_id, message)
    return jsonify({'success': True})

# Новые API маршруты для магазина, достижений и статистики
@app.route('/api/shop/skins')
def get_skins():
    return jsonify(ROCKET_SKINS)

@app.route('/api/shop/boosters')
def get_boosters():
    return jsonify(BOOSTERS)

@app.route('/api/shop/purchase', methods=['POST'])
def purchase_item():
    data = request.get_json()
    user_id = data.get('user_id')
    item_type = data.get('item_type')
    item_id = data.get('item_id')
    
    if user_id not in users_data:
        get_user_balance(user_id)
    
    user_data = users_data[user_id]
    
    if item_type == 'skin':
        if item_id not in ROCKET_SKINS:
            return jsonify({'success': False, 'error': 'Скин не найден'})
        
        skin = ROCKET_SKINS[item_id]
        if user_data['balance'] < skin['price']:
            return jsonify({'success': False, 'error': 'Недостаточно средств'})
        
        if item_id in user_data.get('owned_skins', []):
            return jsonify({'success': False, 'error': 'Скин уже куплен'})
        
        update_user_balance(user_id, -skin['price'])
        user_data.setdefault('owned_skins', []).append(item_id)
        user_data['rocket_skin'] = item_id
        save_data()
        
        return jsonify({'success': True, 'message': f'Скин "{skin["name"]}" успешно куплен!'})
    
    elif item_type == 'booster':
        if item_id not in BOOSTERS:
            return jsonify({'success': False, 'error': 'Бустер не найден'})
        
        booster = BOOSTERS[item_id]
        if user_data['balance'] < booster['price']:
            return jsonify({'success': False, 'error': 'Недостаточно средств'})
        
        expires_at = (datetime.now() + timedelta(seconds=booster['duration'])).isoformat()
        user_data.setdefault('boosters', {})[item_id] = {
            'name': booster['name'],
            'expires_at': expires_at,
            'effect': booster['effect']
        }
        
        update_user_balance(user_id, -booster['price'])
        save_data()
        
        return jsonify({'success': True, 'message': f'Бустер "{booster["name"]}" активирован!'})
    
    return jsonify({'success': False, 'error': 'Неизвестный тип предмета'})

@app.route('/api/achievements/<user_id>')
def get_user_achievements(user_id):
    if user_id not in users_data:
        get_user_balance(user_id)
    
    user_data = users_data[user_id]
    return jsonify({
        'achievements': ACHIEVEMENTS,
        'user_achievements': user_data.get('achievements', [])
    })

# API маршруты для админ-панели
@app.route('/api/admin/stats')
def admin_stats():
    total_users = len(users_data)
    total_games = len(game_history)
    total_profit = sum(game['bet_amount'] for game in game_history if game['result'] == 'lose') - \
                  sum(game['win_amount'] for game in game_history if game['result'] == 'win')
    
    # Простая логика для онлайн пользователей (последние 5 минут)
    online_threshold = datetime.now() - timedelta(minutes=5)
    online_users = sum(1 for user_id, user_data in users_data.items() 
                      if datetime.fromisoformat(user_data.get('created_at', datetime.now().isoformat())) > online_threshold)
    
    return jsonify({
        'total_users': total_users,
        'total_games': total_games,
        'total_profit': total_profit,
        'online_users': online_users
    })

@app.route('/api/admin/set_balance', methods=['POST'])
def admin_set_balance():
    data = request.get_json()
    user_id = data.get('user_id')
    balance = data.get('balance', 0)
    
    if user_id not in users_data:
        get_user_balance(user_id)
    
    users_data[user_id]['balance'] = balance
    save_data()
    
    return jsonify({'success': True})

@app.route('/api/admin/add_balance', methods=['POST'])
def admin_add_balance():
    data = request.get_json()
    user_id = data.get('user_id')
    amount = data.get('amount', 0)
    
    if user_id not in users_data:
        get_user_balance(user_id)
    
    users_data[user_id]['balance'] += amount
    save_data()
    
    return jsonify({'success': True})

@app.route('/api/admin/reset', methods=['POST'])
def admin_reset():
    global users_data, game_history, case_history, chat_messages, events
    users_data = {}
    game_history = []
    case_history = []
    chat_messages = []
    events = []
    save_data()
    return jsonify({'success': True})

@app.route('/api/admin/export')
def admin_export():
    return jsonify({
        'users_data': users_data,
        'game_history': game_history[-1000:],
        'case_history': case_history[-1000:],
        'chat_messages': chat_messages[-1000:],
        'events': events
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)