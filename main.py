import asyncio
import re
import requests
from datetime import datetime
import pytz
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    ContextTypes, MessageHandler, filters, ConversationHandler
)
from telegram.constants import ParseMode

# --- Configuration ---
TOKEN = '8344556214:AAEHn6O5R6D-CsnuSUacbTDYIpv-xRo884k'
ADMIN_ID = 6342470463 

# Conversation States
GET_GAME_ID, GET_ZONE_ID, CONFIRM_PAID, GET_RECEIPT = range(4)

# Temporary Database
user_db = {}

def get_udata(uid, user_obj=None):
    if uid not in user_db:
        name = user_obj.first_name if user_obj else "User"
        user_db[uid] = {'coins': 0, 'history': [], 'name': name}
    return user_db[uid]

def check_mlbb_nickname(user_id, zone_id):
    api_url = f"https://api.isan.eu.org/nickname/ml?id={user_id}&zone={zone_id}"
    try:
        response = requests.get(api_url, timeout=10)
        data = response.json()
        return data.get("name")
    except: return None

# --- Main Menus ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    udata = get_udata(uid, update.effective_user)
    bot_user = await context.bot.get_me()
    
    text = (
        "💎 <b>WELCOME TO SHYO DIAMONDS SHOP</b> 💎\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🎮 Shyo Diamond Shop မှ ကြိုဆိုလိုက်ပါတယ်။\n"
        "အောက်က Menu မှ ရွေးချယ်ဝယ်ယူနိုင်ပါပြီ။\n\n"
        f"💰 သင်၏ Coins: <b>{udata['coins']} Coins</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "⚡ <i>စျေးနှုန်းအသက်သာဆုံးနှင့် အမြန်ဆန်ဆုံး ဝန်ဆောင်မှု</i>"
    )
    
    share_url = f"https://t.me/share/url?url=https://t.me/{bot_user.username}&text=MLBB_Diamond_စျေးအသက်သာဆုံးဝယ်ယူရန်"

    kb = [
        [InlineKeyboardButton("🛒 ဝယ်ယူရန်", callback_data='menu_buy')],
        [InlineKeyboardButton("🎁 Invite", callback_data='menu_inv'), 
         InlineKeyboardButton("💰 My Coins", callback_data='menu_coin')],
        [InlineKeyboardButton("📜 မှာယူမှုမှတ်တမ်း", callback_data='menu_his')],
        [InlineKeyboardButton("🔄 Coin Transfer", callback_data='menu_trans')],
        [InlineKeyboardButton("🔗 Share Bot", url=share_url)],
        [InlineKeyboardButton("📞 Admin ဆက်သွယ်ရန်", url='https://t.me/Shyo29'), 
         InlineKeyboardButton("📖 လမ်းညွှန်ချက်", callback_data='menu_guide')]
    ]
    
    markup = InlineKeyboardMarkup(kb)
    if update.message: 
        await update.message.reply_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)
    else: 
        await update.callback_query.edit_message_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    udata = get_udata(uid)
    data = query.data
    await query.answer()

    if data == 'menu_coin':
        await query.edit_message_text(f"💰 <b>သင်၏ လက်ရှိ Coins: {udata['coins']}</b>", 
                                     reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data='home')]]), parse_mode=ParseMode.HTML)
    elif data == 'menu_inv':
        bot_username = (await context.bot.get_me()).username
        await query.edit_message_text(f"👥 <b>Invite Friend</b>\n\nသင့်ရဲ့ Referral Link: <code>https://t.me/{bot_username}?start={uid}</code>", 
                                     reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data='home')]]), parse_mode=ParseMode.HTML)
    elif data == 'menu_his':
        h_text = "📜 <b>သင်၏ မှာယူမှုမှတ်တမ်း (နောက်ဆုံး ၅ ခု)</b>\n\n" + ("\n".join(udata['history'][-5:]) if udata['history'] else "မှတ်တမ်းမရှိသေးပါ။")
        await query.edit_message_text(h_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data='home')]]), parse_mode=ParseMode.HTML)
    elif data == 'menu_guide':
        guide_text = (
            "📖 <b>Bot အသုံးပြုနည်း လမ်းညွှန်</b>\n\n"
            "၁။ '🛒 ဝယ်ယူရန်' ကိုနှိပ်ပြီး Package ရွေးချယ်ပါ။\n"
            "၂။ Player ID ကို အရင်ပို့ပါ။ ပြီးနောက် Server ID ကို ပို့ပါ။\n"
            "၃။ နာမည်မှန်ကန်ပါက ငွေလွှဲပြီး Screenshot ပို့ပါ။\n"
            "၄။ Admin မှ စစ်ဆေးပြီး ၁ မိနစ်အတွင်း စိန်ထည့်ပေးပါမည်။"
        )
        await query.edit_message_text(guide_text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data='home')]]), parse_mode=ParseMode.HTML)
    elif data == 'menu_buy':
        kb = [
            [InlineKeyboardButton("📅 Weekly Pass (အကြိုက်ဆုံး)", callback_data='cat_w')],
            [InlineKeyboardButton("⚡ Double Diamonds", callback_data='cat_d')],
            [InlineKeyboardButton("💎 Normal Diamonds", callback_data='cat_n')],
            [InlineKeyboardButton("📦 Big Diamonds", callback_data='cat_b')],
            [InlineKeyboardButton("🔙 Back", callback_data='home')]
        ]
        await query.edit_message_text("📦 <b>ဝယ်ယူလိုသော Package အမျိုးအစား ရွေးချယ်ပါ-</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
    
    elif data.startswith('cat_'):
        cat = data.split('_')[1]
        items = []
        if cat == 'w': items = [("Weekly (x1)", 6000), ("Weekly (x2)", 12000), ("Weekly (x3)", 18000)]
        elif cat == 'n': items = [("11💎", 1000), ("22💎", 2000), ("56💎", 4500), ("86💎", 5000), ("172💎", 10000), ("257💎", 15500)]
        elif cat == 'b': items = [("344💎", 20500), ("429💎", 25500), ("514💎", 30500), ("600💎", 35500), ("706💎", 39100), ("9288💎", 450000)]
        elif cat == 'd': items = [("50+50💎", 4500), ("150+150💎", 12000), ("250+250💎", 16200), ("500+500💎", 32500)]
        
        kb = [[InlineKeyboardButton(f"{n} - {p} Ks", callback_data=f'buy_{n}_{p}')] for n, p in items]
        kb.append([InlineKeyboardButton("🔙 Back", callback_data='menu_buy')])
        await query.edit_message_text("🛒 <b>စျေးနှုန်းအသေးစိတ်-</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
    
    elif data == 'home': await start(update, context)
    
    elif data.startswith("adm_"):
        action, t_uid, oid = data.split("_")[1:]
        t_uid = int(t_uid)
        if action == "approve":
            user_db[t_uid]['coins'] += 25
            await context.bot.send_message(t_uid, "✅ <b>စိန်ထည့်သွင်းခြင်း အောင်မြင်ပါသည်!</b>\n\nBonus 25 Coins ထည့်ပေးလိုက်ပါပြီ။ ကျေးဇူးတင်ပါတယ်။", parse_mode=ParseMode.HTML)
            await query.edit_message_caption(caption=query.message.caption + "\n\n✅ အတည်ပြုပြီး (Done)", reply_markup=None)
        elif action == "reject":
            await context.bot.send_message(t_uid, "❌ <b>သင့် Order ငြင်းပယ်ခံရပါသည်!</b>\n\nအချက်အလက်မှားယွင်းနေပါသည်။ Admin ကို ဆက်သွယ်ပါ။", parse_mode=ParseMode.HTML)
            await query.edit_message_caption(caption=query.message.caption + "\n\n❌ ငြင်းပယ်ပြီး (Rejected)", reply_markup=None)

# --- BUY CONVERSATION (ID FIRST, THEN ZONE) ---
async def start_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    _, name, price = query.data.split('_')
    context.user_data.update({'p_name': name, 'p_price': price})
    msg = await query.edit_message_text("🆔 <b>Player ID</b> ကို အရင်ပို့ပေးပါ။\n(ဥပမာ - 12345678)", parse_mode=ParseMode.HTML)
    context.user_data['bot_msg_id'] = msg.message_id
    return GET_GAME_ID

async def get_game_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game_id = update.message.text.strip()
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['bot_msg_id'])
    except: pass
    
    if not game_id.isdigit():
        msg = await update.message.reply_text("❌ ID သည် နံပါတ်များသာ ဖြစ်ရပါမည်။ ပြန်ပို့ပေးပါ။")
        context.user_data['bot_msg_id'] = msg.message_id
        return GET_GAME_ID
    
    context.user_data['u_id'] = game_id
    msg = await update.message.reply_text("🌐 <b>Server (Zone) ID</b> ကို ပို့ပေးပါ။\n(ဥပမာ - 1234)", parse_mode=ParseMode.HTML)
    context.user_data['bot_msg_id'] = msg.message_id
    return GET_ZONE_ID

async def get_zone_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    zone_id = update.message.text.strip()
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['bot_msg_id'])
    except: pass
    
    u_id = context.user_data['u_id']
    wait = await update.message.reply_text("🔍 နာမည်ရှာဖွေနေပါသည်... ခဏစောင့်ပါ။")
    
    nick = check_mlbb_nickname(u_id, zone_id)
    await wait.delete()

    if nick:
        context.user_data.update({'z_id': zone_id, 'nick': nick})
        text = (
            "✅ <b>နာမည်တွေ့ရှိသည်။</b>\n\n"
            f"👤 Game Name: <b>{nick}</b>\n"
            f"🆔 Game ID: {u_id}\n"
            f"🌐 Server ID: {zone_id}\n\n"
            f"📦 Package: {context.user_data['p_name']}\n"
            f"💰 ကျသင့်ငွေ: {context.user_data['p_price']} Ks\n\n"
            "🏦 <b>ငွေလွှဲရန်အကောင့်များ</b>\n"
            "KPay/Wave: 09403384964 (Shin Thant Kyi)\n\n"
            "📌 ငွေလွှဲပြီးပါက '✅ လွှဲပြီးပြီ' ကိုနှိပ်ပါ။"
        )
        msg = await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ လွှဲပြီးပြီ", callback_data='paid')]]), parse_mode=ParseMode.HTML)
        context.user_data['bot_msg_id'] = msg.message_id
        return CONFIRM_PAID
    else:
        msg = await update.message.reply_text("❌ ID သို့မဟုတ် Zone ID မှားနေပါသည်။ Player ID ကို ပြန်ပို့ပါ။")
        context.user_data['bot_msg_id'] = msg.message_id
        return GET_GAME_ID

async def ask_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    msg = await query.edit_message_text("📤 <b>ငွေလွှဲပြေစာ ပို့ပါ</b>\n\nScreenshot ပို့ပေးပါ။")
    context.user_data['bot_msg_id'] = msg.message_id
    return GET_RECEIPT

async def get_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['bot_msg_id'])
    except: pass
    
    oid = f"ORD{datetime.now(pytz.timezone('Asia/Yangon')).strftime('%y%m%d%H%M%S')}"
    uid = update.effective_user.id
    admin_text = (
        f"🆕 <b>Order အသစ်</b>\n\n"
        f"👤 Nick: {context.user_data['nick']}\n"
        f"🆔 ID: {context.user_data['u_id']} ({context.user_data['z_id']})\n"
        f"📦 Package: {context.user_data['p_name']}\n"
        f"💰 Price: {context.user_data['p_price']} Ks\n"
        f"🆔 Order ID: {oid}"
    )
    
    kb = [[InlineKeyboardButton("✅ အတည်ပြု", callback_data=f"adm_approve_{uid}_{oid}"), 
           InlineKeyboardButton("❌ ငြင်းပယ်", callback_data=f"adm_reject_{uid}_{oid}")]]
    
    await context.bot.send_photo(ADMIN_ID, update.message.photo[-1].file_id, caption=admin_text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
    await update.message.reply_text(f"⏳ Admin စစ်ဆေးနေပါသည်။\nOrder ID: <code>{oid}</code>", parse_mode=ParseMode.HTML)
    return ConversationHandler.END

# --- Main ---
def main():
    app = Application.builder().token(TOKEN).build()
    
    buy_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_buy, pattern='^buy_')],
        states={
            GET_GAME_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_game_id)],
            GET_ZONE_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_zone_id)],
            CONFIRM_PAID: [CallbackQueryHandler(ask_receipt, pattern='^paid$')],
            GET_RECEIPT: [MessageHandler(filters.PHOTO, get_receipt)],
        },
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)],
        allow_reentry=True
    )
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(buy_conv)
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.run_polling()

if __name__ == '__main__': main()
