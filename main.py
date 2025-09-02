# --- كل الكود السابق يبقى كما هو ---
import os
import requests
import json
import random
import time
from datetime import datetime
import pytz
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import threading
from flask import Flask

# --- استيراد القوائم من ملف posts.py ---
from posts import polls_list, texts_list, puzzles_list, games_list

# --- الإعدادات الأساسية (تم التعديل هنا) ---
BOT_TOKEN = os.environ['BOT_TOKEN'] # <-- هذا هو السطر الجديد الذي يقرأ التوكن من Secrets
CHANNEL_ID = "@LIKE_LIKE_5"
AUTHORIZED_USERS = ["Moko250"]

# --- إعدادات التوقيت ---
TIMEZONE = "Asia/Baghdad"
ALLOWED_HOURS = range(6, 24) 

# --- ملفات الحالة ---
PUBLISHED_POSTS_FILE = "published_posts.json"
LAST_POST_TYPE_FILE = "last_post_type.json"

# --- إعداد البوت ---
bot = telebot.TeleBot(BOT_TOKEN)

# --- دوال مساعدة (تحميل/حفظ الحالة) ---
def load_json_file(filename, default_data):
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f: content = f.read()
            if not content: return default_data
            return json.loads(content)
        except (json.JSONDecodeError, IOError): return default_data
    return default_data

def save_json_file(filename, data):
    with open(filename, 'w') as f: json.dump(data, f, indent=4)

# --- دوال النشر (مع إصلاح النجوم) ---
def send_telegram_poll(question, options):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPoll"
    cleaned_question = question.strip().strip('**')
    payload = {'chat_id': CHANNEL_ID, 'question': cleaned_question, 'options': json.dumps(options), 'is_anonymous': True}
    try:
        response = requests.post(url, data=payload)
        return response.json().get('ok')
    except Exception as e:
        print(f"Error in send_telegram_poll: {e}")
        return False

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {'chat_id': CHANNEL_ID, 'text': text, 'parse_mode': 'Markdown'}
    try:
        response = requests.post(url, data=payload)
        return response.json().get('ok')
    except Exception as e:
        print(f"Error in send_telegram_message: {e}")
        return False

# --- دالة النشر (للنشر الفوري والتلقائي) ---
def publish_post_by_type(post_type, is_auto=False):
    published_posts = load_json_file(PUBLISHED_POSTS_FILE, {})
    type_map = {"poll": (polls_list, "polls"), "text": (texts_list, "texts"), "puzzle": (puzzles_list, "puzzles"), "game": (games_list, "games")}
    if post_type not in type_map: return "❌ نوع منشور غير صالح."
    post_list, key = type_map[post_type]
    available_posts = [i for i in range(len(post_list)) if i not in published_posts.get(key, [])]
    if not available_posts: return f"لا يوجد منشورات جديدة في قسم '{post_type}'."
    idx = random.choice(available_posts)
    post_content = post_list[idx]
    success = False
    if post_type == "poll":
        if 'content' in post_content and 'options' in post_content:
            success = send_telegram_poll(post_content['content'], post_content['options'])
    else:
        if 'content' in post_content:
            success = send_telegram_message(post_content['content'])
    if success:
        published_posts.setdefault(key, []).append(idx)
        save_json_file(PUBLISHED_POSTS_FILE, published_posts)
        save_json_file(LAST_POST_TYPE_FILE, {"type": post_type})
        if is_auto: return f"✅ (تلقائي) تم نشر منشور من قسم '{post_type}'."
        return f"✅ تم نشر منشور فوري من قسم '{post_type}' بنجاح!"
    else:
        if is_auto: return f"❌ (تلقائي) خطأ في نشر قسم '{post_type}'."
        return f"❌ حدث خطأ أثناء نشر منشور من قسم '{post_type}'."

# --- منطق النشر التلقائي (النظام الدائم) ---
def auto_poster_logic():
    print("تم بدء خدمة النشر التلقائي (النظام الدائم - 3 ساعات)...")
    tz = pytz.timezone(TIMEZONE)
    
    while True:
        print(f"النشر التلقائي: سأنام لمدة 3 ساعات. الوقت الحالي: {datetime.now(tz).strftime('%H:%M:%S')}")
        time.sleep(3 * 60 * 60) # 3 ساعات
        
        now = datetime.now(tz)
        print(f"النشر التلقائي: استيقظت. الوقت الحالي: {now.strftime('%H:%M:%S')}")

        if now.hour not in ALLOWED_HOURS:
            print(f"النشر التلقائي: الوقت خارج النطاق المسموح ({now.hour}). سأتخطى هذه المرة.")
            continue

        last_post = load_json_file(LAST_POST_TYPE_FILE, {})
        last_type = last_post.get("type")
        
        all_types = ["poll", "text", "puzzle", "game"]
        possible_types = [t for t in all_types if t != last_type]
        
        if "poll" in possible_types:
            possible_types.extend(["poll", "poll"])

        chosen_type = random.choice(possible_types)
        
        print(f"النشر التلقائي: تم اختيار قسم '{chosen_type}' للنشر.")
        result = publish_post_by_type(chosen_type, is_auto=True)
        print(f"النشر التلقائي: {result}")


# --- (بقية الكود: الأزرار والأوامر تبقى كما هي تماماً) ---
def main_menu_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(InlineKeyboardButton("🚀 نشر فوري متحكم به", callback_data='publish_menu'), InlineKeyboardButton("📜 السجل", callback_data='log'), InlineKeyboardButton("📊 إحصائيات عامة", callback_data='stats'))
    return keyboard

def publish_menu_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(InlineKeyboardButton("❓ لو خيروك", callback_data='publish_poll'), InlineKeyboardButton("💡 معلومات", callback_data='publish_text'), InlineKeyboardButton("🧠 ألغاز", callback_data='publish_puzzle'), InlineKeyboardButton("🎮 ألعاب", callback_data='publish_game'))
    keyboard.add(InlineKeyboardButton("⬅️ رجوع", callback_data='main_menu'))
    return keyboard

@bot.message_handler(commands=['start'])
def send_welcome(message):
    if message.from_user.username not in AUTHORIZED_USERS: bot.reply_to(message, "عذراً، هذا البوت خاص."); return
    welcome_text = "أهلاً بك يا مالك البوت! 👋\n\nاختر أحد الأوامر من القائمة للتحكم بي:"
    bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    if call.from_user.username not in AUTHORIZED_USERS: bot.answer_callback_query(call.id, "عذراً، أنت غير مصرح لك."); return
    if call.data == 'main_menu': bot.edit_message_text("القائمة الرئيسية:", call.message.chat.id, call.message.message_id, reply_markup=main_menu_keyboard())
    elif call.data == 'publish_menu': bot.edit_message_text("اختر نوع المنشور الذي تريد نشره فورياً:", call.message.chat.id, call.message.message_id, reply_markup=publish_menu_keyboard())
    elif call.data.startswith('publish_'):
        post_type = call.data.split('_')[1]
        bot.answer_callback_query(call.id, f"جاري نشر منشور '{post_type}'...")
        result_message = publish_post_by_type(post_type)
        bot.send_message(call.message.chat.id, result_message)
    elif call.data == 'log':
        bot.answer_callback_query(call.id, "جاري جلب السجل...")
        published_posts = load_json_file(PUBLISHED_POSTS_FILE, {})
        polls_count = len(published_posts.get("polls", [])); texts_count = len(published_posts.get("texts", [])); puzzles_count = len(published_posts.get("puzzles", [])); games_count = len(published_posts.get("games", []))
        total_count = polls_count + texts_count + puzzles_count + games_count
        log_text = f"📜 **سجل المنشورات** 📜\n\nإجمالي ما تم نشره: **{total_count}** منشور\n\n**التفاصيل:**\n- ❓ لو خيروك: **{polls_count}**\n- 💡 معلومات: **{texts_count}**\n- 🧠 ألغاز: **{puzzles_count}**\n- 🎮 ألعاب: **{games_count}**"
        bot.send_message(call.message.chat.id, log_text, parse_mode="Markdown")
    elif call.data == 'stats':
        bot.answer_callback_query(call.id, "جاري جلب الإحصائيات العامة...")
        try:
            member_count = bot.get_chat_members_count(CHANNEL_ID)
            published = load_json_file(PUBLISHED_POSTS_FILE, {})
            remaining_polls = len(polls_list) - len(published.get("polls", [])); remaining_texts = len(texts_list) - len(published.get("texts", [])); remaining_puzzles = len(puzzles_list) - len(published.get("puzzles", [])); remaining_games = len(games_list) - len(published.get("games", []))
            stats_text = f"📊 **إحصائيات عامة** 📊\n\n👥 **مشتركي القناة:** {member_count}\n\n**المنشورات المتبقية:**\n- ❓ لو خيروك: **{remaining_polls}**\n- 💡 معلومات: **{remaining_texts}**\n- 🧠 ألغاز: **{remaining_puzzles}**\n- 🎮 ألعاب: **{remaining_games}**"
            bot.send_message(call.message.chat.id, stats_text, parse_mode="Markdown")
        except Exception: bot.send_message(call.message.chat.id, "❌ حدث خطأ. **تأكد من أن البوت هو أدمن في القناة.**", parse_mode="Markdown")

# --- الجزء الجديد: خادم الويب لإبقاء البوت مستيقظاً ---
app = Flask('')
@app.route('/')
def home():
    return "Bot is alive!"

def run_flask():
  app.run(host='0.0.0.0',port=8080)
# ---------------------------------------------------------


# --- التشغيل ---
if __name__ == "__main__":
    try: import pytz
    except ImportError: os.system('pip install pytz')
    try: from flask import Flask
    except ImportError: os.system('pip install Flask')
    
    # تشغيل خادم الويب في خيط منفصل
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # تشغيل البوت في خيط منفصل
    poster_thread = threading.Thread(target=auto_poster_logic, daemon=True)
    poster_thread.start()
    
    print("تم بدء خدمة استقبال الأوامر وخادم الويب...")
    bot.polling()
    