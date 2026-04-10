
import random
import string
import logging
import sqlite3
import json
from database import *
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, ContextTypes, filters
)
from datetime import datetime


BOT_TOKEN = "8335833899:AAEhOYSVoPS5yZpY99BgapCkVWT7ohP77us"
ADMIN_GROUP_ID = -1003653990502

logging.basicConfig(level=logging.INFO)



(
    MENU,
    DEP_TIME, DEP_UTR, DEP_AMT, DEP_IMG, DEP_PDF, DEP_PASS, DEP_MOBILE,
    LOGIN_IMG, LOGIN_DESC,
    WD_TIME, WD_IMG, WD_ID,
    MATCH_MOBILE, MATCH_NAME, MATCH_DESC,
    BANK_MOBILE, BANK_ACC, BANK_IFSC,
    BUG_DESC, BUG_IMG,PREVIEW,
    CONFIRM
) = range(23)
SUGGESTION_TEXT = 50




async def delete_ticket_messages(context, ticket_id):

    cursor.execute("""
    SELECT messages FROM tickets
    WHERE ticket_id=?
    """, (ticket_id,))

    row = cursor.fetchone()
    if not row:
        return

    msgs = json.loads(row[0])

    for mid in msgs:
        try:
            await context.bot.delete_message(
                chat_id=ADMIN_GROUP_ID,
                message_id=mid
            )
        except:
            pass










TIME_FORMAT = "%d-%m-%Y %H:%M"


def parse_user_time(text):
    try:
        return datetime.strptime(text, TIME_FORMAT)
    except:
        return None


def calculate_priority(issue, user_time):

    now = datetime.now()
    diff_hours = (now - user_time).total_seconds() / 3600

    # ===== DEPOSIT =====
    if issue == "Deposit Issue":

        if diff_hours <= 3:
            return "LOW"

        elif diff_hours <= 24:
            return "MEDIUM"

        else:
            return "HIGH"

    # ===== WITHDRAW =====
    if issue == "Withdrawal Issue":

        if diff_hours < 24:
            return "BLOCK"

        elif diff_hours <= 36:
            return "LOW"

        elif diff_hours <= 48:
            return "MEDIUM"

        else:
            return "HIGH"

    return "MEDIUM"









async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    # Detect message source
    if update.message:
        msg = update.message
    else:
        await update.callback_query.answer()
        msg = update.callback_query.message

    # ================= CHECK OPEN TICKET ================= #

    open_ticket = get_open_ticket(user_id)
    if open_ticket:
        await msg.reply_text(
            "⚠️ You already have an open ticket.\n"
            "Please wait until it is resolved."
        )
        return ConversationHandler.END

    # ================= MENU ================= #

    keyboard = [
        [InlineKeyboardButton("💵 Deposit Issue", callback_data="deposit")],
        [InlineKeyboardButton("🔐 Login Issue", callback_data="login")],
        [InlineKeyboardButton("💰 Withdrawal Issue", callback_data="withdraw")],
        [InlineKeyboardButton("🏏 Match Issue", callback_data="match")],
        [InlineKeyboardButton("🏦 Bank Change", callback_data="bank")],
        [InlineKeyboardButton("🐞 Technical Bug", callback_data="bug")],
        [InlineKeyboardButton("💡 Suggestion", callback_data="suggest")],
        [InlineKeyboardButton("📢 Promote App", callback_data="promo")]
    ]

    await msg.reply_text(
        "🤖 *Test Support Bot by @legendforsure*\n\nSelect your issue 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

    return MENU



async def remove_buttons(update):
    try:
        await update.callback_query.message.edit_reply_markup(None)
    except:
        pass



async def deposit(update, context):
    query = update.callback_query
    await query.edit_message_text("🕒 Enter transaction time:\n"
                                  "Example: `14-02-2026 18:44`",
                                  parse_mode="Markdown"
                                  )
    return DEP_TIME


async def dep_time(update, context):

    text = update.message.text.strip()

    user_time = parse_user_time(text)

    if not user_time:
        await update.message.reply_text(
            "❌ Invalid format.\n"
            "Use: DD-MM-YYYY HH:MM\n"
            "Example: 14-02-2026 18:44"
             )
        return DEP_TIME

    if user_time > datetime.now():
        await update.message.reply_text(
            "❌ Time cannot be in future."
        )
        return DEP_TIME

    context.user_data["time"] = text

    # Calculate priority
    priority = calculate_priority(
        "Deposit Issue",
        user_time
    )

    context.user_data["priority"] = priority

    await update.message.reply_text("🔢 Enter 12-digit UTR:")

    return DEP_UTR



async def dep_utr(update, context):
    utr = update.message.text.strip()

    if not utr.isdigit() or len(utr) != 12:
        await update.message.reply_text("❌ UTR must be exactly 12 digits.")
        return DEP_UTR

    context.user_data["utr"] = utr
    await update.message.reply_text("💰 Enter amount paid:")
    return DEP_AMT


async def dep_amt(update, context):
    amount = update.message.text.strip()

    if not amount.isdigit():
        await update.message.reply_text("❌ Enter valid amount (numbers only).")
        return DEP_AMT

    context.user_data["amount"] = amount
    await update.message.reply_text("📸 Upload payment screenshot:")
    return DEP_IMG


async def dep_img(update, context):
    if not update.message.photo:
        await update.message.reply_text("❌ Please upload a screenshot image.")
        return DEP_IMG

    context.user_data["img"] = update.message.photo[-1].file_id
    await update.message.reply_text("📄 Upload bank statement PDF:")
    return DEP_PDF


async def dep_pdf(update, context):
    if not update.message.document:
        await update.message.reply_text("❌ Please upload a PDF file.")
        return DEP_PDF

    if not update.message.document.mime_type == "application/pdf":
        await update.message.reply_text("❌ Only PDF files allowed.")
        return DEP_PDF

    context.user_data["pdf"] = update.message.document.file_id
    await update.message.reply_text("🔐 Enter PDF password or type *no*:")
    return DEP_PASS


async def dep_pass(update, context):
    text = update.message.text.strip()

    if not text:
        await update.message.reply_text("❌ Please enter password or 'no'.")
        return DEP_PASS

    context.user_data["pass"] = text
    await update.message.reply_text("📱 Enter 10-digit mobile number:")
    return DEP_MOBILE


async def dep_mobile(update, context):
    mobile = update.message.text.strip()

    if not mobile.isdigit() or len(mobile) != 10:
        await update.message.reply_text("❌ Mobile number must be 10 digits.")
        return DEP_MOBILE

    context.user_data["mobile"] = mobile

    
    return await confirm(update, context, "Deposit Issue")




async def login(update, context):
    await remove_buttons(update)
    await update.callback_query.message.reply_text(
        "📸 Please upload login issue screenshot:"
    )
    return LOGIN_IMG


async def login_img(update, context):
   
    if not update.message.photo:
        await update.message.reply_text(
            "❌ Please upload a valid screenshot image."
        )
        return LOGIN_IMG

    context.user_data["img"] = update.message.photo[-1].file_id

    await update.message.reply_text(
        "✍️ Describe your login issue clearly:"
    )
    return LOGIN_DESC


async def login_desc(update, context):
    text = update.message.text.strip()

    if not text or len(text) < 5:
        await update.message.reply_text(
            "❌ Description too short. Please explain properly."
        )
        return LOGIN_DESC

    context.user_data["desc"] = text

    return await confirm(update, context, "Login Issue")





async def withdraw(update, context):
    await remove_buttons(update)
    await update.callback_query.message.reply_text(
        "🕒 Enter withdrawal time (e.g. 11:45 AM, 24 Jan):"
    )
    return WD_TIME


async def wd_time(update, context):

    text = update.message.text.strip()

    user_time = parse_user_time(text)

    if not user_time:
        await update.message.reply_text(
            "❌ Invalid format.\n"
            "Use: DD-MM-YYYY HH:MM"
        )
        return WD_TIME

    if user_time > datetime.now():
        await update.message.reply_text(
            "❌ Time cannot be in future."
        )
        return WD_TIME

    priority = calculate_priority(
        "Withdrawal Issue",
        user_time
    )

    # 🚫 BLOCK if < 24 hrs
    if priority == "BLOCK":
        await update.message.reply_text(
            "⏳ Withdrawal is under processing.\n"
            "Please wait 24 hrs before raising ticket."
        )
        return ConversationHandler.END

    context.user_data["time"] = text
    context.user_data["priority"] = priority

    await update.message.reply_text(
        "📸 Upload withdrawal screenshot:"
    )

    return WD_IMG



async def wd_img(update, context):
    # ❌ If user sends something other than image
    if not update.message.photo:
        await update.message.reply_text(
            "❌ Please upload a valid screenshot image."
        )
        return WD_IMG

    context.user_data["img"] = update.message.photo[-1].file_id
    await update.message.reply_text("🆔 Enter Withdrawal ID (e.g. WD123456):")
    return WD_ID


async def wd_id(update, context):
    wdid = update.message.text.strip()

    
    if not wdid or len(wdid) < 5:
        await update.message.reply_text(
            "❌ Invalid Withdrawal ID. Please enter correct ID."
        )
        return WD_ID

    context.user_data["wdid"] = wdid

    return await confirm(update, context, "Withdrawal Issue")



async def match(update, context):
    await remove_buttons(update)
    await update.callback_query.message.reply_text(
        "📱 Enter your registered mobile number:"
    )
    return MATCH_MOBILE


async def match_mobile(update, context):
    mobile = update.message.text.strip()

    
    if not mobile.isdigit() or len(mobile) != 10:
        await update.message.reply_text(
            "❌ Invalid mobile number.\nPlease enter a 10-digit number."
        )
        return MATCH_MOBILE

    context.user_data["mobile"] = mobile
    await update.message.reply_text("🏏 Enter match name:")
    return MATCH_NAME


async def match_name(update, context):
    match_name = update.message.text.strip()

    if len(match_name) < 3:
        await update.message.reply_text(
            "❌ Match name too short.\nPlease enter correct match name."
        )
        return MATCH_NAME

    context.user_data["match"] = match_name
    await update.message.reply_text("✍️ Describe your issue clearly:")
    return MATCH_DESC


async def match_desc(update, context):
    desc = update.message.text.strip()

    if len(desc) < 10:
        await update.message.reply_text(
            "❌ Description too short.\nPlease explain the issue properly."
        )
        return MATCH_DESC

    context.user_data["desc"] = desc

    return await confirm(update, context, "Match Issue")





async def bank(update, context):
    await remove_buttons(update)
    await update.callback_query.message.reply_text(
        "📱 Enter your registered mobile number:"
    )
    return BANK_MOBILE


async def bank_mobile(update, context):
    mobile = update.message.text.strip()

 
    if not mobile.isdigit() or len(mobile) != 10:
        await update.message.reply_text(
            "❌ Invalid mobile number.\nPlease enter a valid 10-digit number."
        )
        return BANK_MOBILE

    context.user_data["mobile"] = mobile
    await update.message.reply_text("🏦 Enter new bank account number:")
    return BANK_ACC


async def bank_acc(update, context):
    acc = update.message.text.strip()

 
    if not acc.isdigit() or len(acc) < 6:
        await update.message.reply_text(
            "❌ Invalid account number.\nPlease enter a valid bank account number."
        )
        return BANK_ACC

    context.user_data["acc"] = acc
    await update.message.reply_text("🏧 Enter IFSC code:")
    return BANK_IFSC


async def bank_ifsc(update, context):
    ifsc = update.message.text.strip().upper()

   
    if len(ifsc) != 11 or not ifsc[:4].isalpha():
        await update.message.reply_text(
            "❌ Invalid IFSC code.\nExample: SBIN0001234"
        )
        return BANK_IFSC

    context.user_data["ifsc"] = ifsc

    return await confirm(update, context, "Bank Change")




async def bug(update, context):
    await remove_buttons(update)
    await update.callback_query.message.reply_text(
        "✍️ Please describe the bug clearly:"
    )
    return BUG_DESC


async def bug_desc(update, context):
    desc = update.message.text.strip()

  
    if not desc or len(desc) < 10:
        await update.message.reply_text(
            "❌ Description too short.\nPlease explain the issue properly."
        )
        return BUG_DESC

    context.user_data["desc"] = desc
    await update.message.reply_text("📸 Upload screenshot of the issue:")
    return BUG_IMG


async def bug_img(update, context):
  
    if not update.message.photo:
        await update.message.reply_text(
            "❌ Please upload a valid screenshot image."
        )
        return BUG_IMG

    context.user_data["img"] = update.message.photo[-1].file_id

    return await confirm(update, context, "Technical Bug")



async def suggest_start(update, context):
    await update.callback_query.message.edit_reply_markup(None)
    await update.callback_query.message.reply_text(
        "💡 Please write your suggestion to improve our app:"
    )
    return SUGGESTION_TEXT
async def save_suggestion(update, context):
    user = update.effective_user
    text = update.message.text

    msg = f"""
💡 *New Suggestion*

👤 User: @{user.username if user.username else user.first_name}
🆔 User ID: {user.id}

📝 Suggestion:
{text}
"""

    sent = await context.bot.send_message(
        chat_id=ADMIN_GROUP_ID,
        text=msg,
     
    )

    
    try:
        await context.bot.pin_chat_message(
            chat_id=ADMIN_GROUP_ID,
            message_id=sent.message_id
        )
    except:
        pass  

    await update.message.reply_text(
        "✅ Thank you! Your suggestion has been sent to our team."
    )

    return ConversationHandler.END


async def promote_app(update, context):
    await update.callback_query.message.edit_reply_markup(None)

    await update.callback_query.message.reply_text(
        "📢 *Promote Our App*\n\n"
        "For promotions, advertisements or partnerships,\n"
        "please contact 👇\n\n"
        "👉 @legendforsure",
       
    )

    return ConversationHandler.END


def generate_ticket():

    while True:

        code = "TK" + "".join(
            random.choices(
                string.ascii_uppercase + string.digits,
                k=6
            )
        )

        # check DB
        cursor.execute(
            "SELECT ticket_id FROM tickets WHERE ticket_id=?",
            (code,)
        )

        if not cursor.fetchone():
            return code

async def confirm(update, context, issue):
    ticket = generate_ticket()
    context.user_data["ticket"] = ticket
    context.user_data["issue"] = issue

    data = context.user_data

    # ✅ Base preview
    preview = f"""
🧾 *Ticket Preview*

🎫 Ticket ID: `{ticket}`
📌 Issue: {issue}
"""

    # ✅ Dynamic fields
    if data.get("time"):
        preview += f"\n🕒 Time: {data['time']}"

    if data.get("utr"):
        preview += f"\n💳 UTR: `{data['utr']}`"

    if data.get("amount"):
        preview += f"\n💰 Amount: ₹{data['amount']}"

    if data.get("mobile"):
        preview += f"\n📱 Mobile: `{data['mobile']}`"

    if data.get("acc"):
        preview += f"\n🏦 Account: `{data['acc']}`"

    if data.get("ifsc"):
        preview += f"\n🏧 IFSC: `{data['ifsc']}`"

    if data.get("pass"):
        preview += f"\n🔐 Password: `{data['pass']}`"

    if data.get("desc"):
        preview += f"\n📝 Description:\n{data['desc']}"

    # ✅ Buttons
    buttons = [
        [InlineKeyboardButton("✅ Confirm Ticket", callback_data="confirm_ticket")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel_ticket")]
    ]

    # ✅ Send message
    await update.message.reply_text(
        preview,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

    return PREVIEW



async def preview_handler(update, context):
    query = update.callback_query
    await query.answer()

    if query.data == "cancel_ticket":
        await query.message.edit_text("❌ Ticket creation cancelled.")
        context.user_data.clear()
        return ConversationHandler.END

    if query.data == "confirm_ticket":
        return await submit(update, context)



async def submit(update, context):
    await remove_buttons(update)

    data = context.user_data
    tid = data["ticket"]

    # ================= ADMIN MESSAGE =================
    admin_text = f"""
🧾 *NEW SUPPORT TICKET*

🎫 Ticket ID: `{tid}`
📌 Issue: {data['issue']}
🏷️ Priority: {data.get('priority','MEDIUM')}
"""

    if data.get("time"):
        admin_text += f"\n🕒 Time: {data['time']}"

    if data.get("utr"):
        admin_text += f"\n💳 UTR: `{data['utr']}`"

    if data.get("amount"):
        admin_text += f"\n💰 Amount: ₹`{data['amount']}`"

    if data.get("mobile"):
        admin_text += f"\n📱 Mobile: `{data['mobile']}`"

    if data.get("acc"):
        admin_text += f"\n🏦 Account: `{data['acc']}`"

    if data.get("ifsc"):
        admin_text += f"\n🏧 IFSC: `{data['ifsc']}`"

    if data.get("pass"):
        admin_text += f"\n🔐 Password: `{data['pass']}`"

    if data.get("desc"):
        admin_text += f"\n📝 Description:\n{data['desc']}"

    # ✅ Buttons
    buttons = [
        [InlineKeyboardButton("✅ Solved", callback_data=f"solve_{tid}")],
        [InlineKeyboardButton("❌ Fake", callback_data=f"fake_{tid}")],
        [InlineKeyboardButton("✉️ Custom", callback_data=f"custom_{tid}")]
    ]

    # ✅ Send to admin
    msg_main = await context.bot.send_message(
        chat_id=ADMIN_GROUP_ID,
        text=admin_text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )

    msg_ids = [msg_main.message_id]

    # ================= MEDIA =================
    if "img" in data:
        img = await context.bot.send_photo(
            ADMIN_GROUP_ID,
            data["img"]
        )
        msg_ids.append(img.message_id)

    if "pdf" in data:
        pdf = await context.bot.send_document(
            ADMIN_GROUP_ID,
            data["pdf"]
        )
        msg_ids.append(pdf.message_id)

    # ================= DATABASE =================
    ticket_json = json.dumps(data)
    messages_json = json.dumps(msg_ids)

    insert_ticket(
        tid,
        update.effective_user.id,
        data["issue"],
        "OPEN",
        ticket_json,
        messages_json,
        data.get("priority")
    )

    # ================= USER MESSAGE =================
    user_text = f"""
✅ *Ticket created successfully!*

🎫 Ticket ID: `{tid}`
📌 Issue: {data['issue']}
🏷️ Priority: {data.get('priority','MEDIUM')}
"""

    if data.get("time"):
        user_text += f"\n🕒 Time: {data['time']}"

    if data.get("utr"):
        user_text += f"\n💳 UTR: `{data['utr']}`"

    if data.get("amount"):
        user_text += f"\n💰 Amount: ₹`{data['amount']}`"

    if data.get("mobile"):
        user_text += f"\n📱 Mobile: `{data['mobile']}`"

    if data.get("acc"):
        user_text += f"\n🏦 Account: `{data['acc']}`"

    if data.get("ifsc"):
        user_text += f"\n🏧 IFSC: `{data['ifsc']}`"

    if data.get("pass"):
        user_text += f"\n🔐 Password: `{data['pass']}`"

    if data.get("desc"):
        user_text += f"\n📝 Description:\n{data['desc']}"

    # ✅ Send to user
    await update.callback_query.message.edit_text(
        user_text,
        parse_mode="Markdown"
    )

    return ConversationHandler.END


async def admin_action(update, context):

    query = update.callback_query
    await query.answer()


    await query.message.edit_reply_markup(None)
    data = query.data

    parts = data.split("_")

    action = parts[0]

    # ignore reopen button
    if action == "user":
        return

    tid = (parts[-1])

    if action == "solve":

        closed_at = datetime.now().strftime("%d-%m-%Y %H:%M")

        close_ticket(tid, closed_at)

        ticket = get_ticket(tid)
        user_id = ticket[1]

        await context.bot.send_message(
            chat_id=user_id,
            text=f"✅ Your ticket #{tid} resolved"
        )

    elif action == "fake":

        update_status(tid, "closed")

        ticket = get_ticket(tid)
        user_id = ticket[1]

        await context.bot.send_message(
            chat_id=user_id,
            text=f"❌ Ticket #{tid} marked fake"
        )

    elif action == "custom":

        context.bot_data["reply_ticket"] = tid

        update_status(tid, "REVIEW")

        await query.message.reply_text(
            "Send reply message\nIt will be forwarded to the user."
        )


# ===================================================== #

async def admin_reply(update, context):

    # Ensure admin is replying to bot message
    if not update.message.reply_to_message:
        return

    tid = context.bot_data.get("reply_ticket")
    if not tid:
        return

    # Fetch ticket again (safe way instead of TICKETS dict)
    ticket = get_ticket(tid)

    if not ticket:
        await update.message.reply_text("❌ Ticket not found.")
        return

    user_id = ticket[1]

    # Send reply to user
    await context.bot.send_message(
        chat_id=user_id,
        text=f"📩 Support Reply (Ticket {tid}):\n\n{update.message.text}"
    )

    await update.message.reply_text("✅ Message sent.")

    # Clear reply mode
    context.bot_data.pop("reply_ticket", None)






async def solve_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    # ================= MUST REPLY CHECK ================= #

    if not update.message.reply_to_message:
        return await update.message.reply_text(
            "❌ Reply to a ticket message to use /solve"
        )

    text = update.message.reply_to_message.text

    # ================= EXTRACT TICKET ID ================= #

    import re

    match = re.search(r"Ticket ID:\s*([A-Z0-9]+)", text)

    if not match:
        return await update.message.reply_text(
            "❌ Ticket ID not found."
        )

    tid = match.group(1)

    # ================= FETCH FROM DATABASE ================= #

    ticket = get_ticket(tid)

    if not ticket:
        return await update.message.reply_text(
            "❌ Ticket not found."
        )

    user_id = ticket[1]
    issue   = ticket[2]
    data_json = ticket[4]

    import json
    data = json.loads(data_json)

    # ================= UPDATE STATUS ================= #

    from datetime import datetime

    closed_at = datetime.now().strftime("%d-%m-%Y %H:%M")
    close_ticket(tid, closed_at)

    # ================= DELETE OLD ADMIN MESSAGES ================= #

    try:
        await delete_ticket_messages(context, tid)
    except Exception:
        pass

    # ================= BUILD FINAL ADMIN MESSAGE ================= #

    user = update.effective_user

    admin_name = (
        f"@{user.username}"
        if user.username
        else user.first_name.replace("_", "\\_")
    )

    final_text = f"""✅ *TICKET SOLVED*

👤 User: @{user.username if user.username else user.first_name}
👤 Solved By: {admin_name}
🎫 Ticket ID: `{tid}`
📌 Issue: {issue}
"""

    # ✅ Dynamic fields (INSIDE FUNCTION)
    if data.get("mobile"):
        final_text += f"\n📱 Mobile: `{data['mobile']}`"

    if data.get("amount"):
        final_text += f"\n💰 Amount: ₹{data['amount']}"

    if data.get("utr"):
        final_text += f"\n💳 UTR: `{data['utr']}`"

    if data.get("time"):
        final_text += f"\n🕒 Time: {data['time']}"

    if data.get("acc"):
        final_text += f"\n🏦 Account: `{data['acc']}`"

    if data.get("ifsc"):
        final_text += f"\n🏧 IFSC: `{data['ifsc']}`"

    if data.get("pass"):
        final_text += f"\n🔐 Password: `{data['pass']}`"

    if data.get("desc"):
        final_text += f"\n📝 Description:\n{data['desc']}"

    final_text += "\n\n🟢 Status: CLOSED"

    # ================= SEND MESSAGE ================= #

    final_msg = await context.bot.send_message(
        chat_id=update.message.reply_to_message.chat.id,
        text=final_text,
        parse_mode="Markdown"
    )

    # ================= PIN MESSAGE ================= #

    try:
        await final_msg.pin()
    except Exception:
        pass

    # ================= USER NOTIFICATION ================= #

    await context.bot.send_message(
        chat_id=user_id,
        text=(
            f"✅ Your ticket #{tid} has been solved.\n"
            f"Thank you for contacting support."
        )
    )



async def fake_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):

    # ================= MUST REPLY CHECK ================= #

    if not update.message.reply_to_message:
        return await update.message.reply_text(
            "❌ Reply to a ticket message."
        )

    reply_msg = update.message.reply_to_message

    # ================= SAFE TEXT EXTRACTION ================= #

    text = reply_msg.text or reply_msg.caption

    if not text:
        return await update.message.reply_text(
            "❌ Could not read ticket message text."
        )

    # ================= EXTRACT TICKET ID ================= #

    import re

    match = re.search(r"Ticket ID:\s*([A-Z0-9]+)", text)

    if not match:
        return await update.message.reply_text(
            "❌ Ticket ID not found."
        )

    tid = match.group(1)

    # ================= FETCH FROM DB ================= #

    ticket = get_ticket(tid)

    if not ticket:
        return await update.message.reply_text(
            "❌ Ticket not found."
        )

    user_id = ticket[1]
    issue   = ticket[2]
    data_json = ticket[4]

    import json
    data = json.loads(data_json)

    # ================= UPDATE STATUS ================= #

    from datetime import datetime

    closed_at = datetime.now().strftime("%d-%m-%Y %H:%M")

    update_status(tid, "CLOSED")  # ✅ FIXED
    close_ticket(tid, closed_at)

    # ================= DELETE OLD ADMIN MSG ================= #

    try:
        await delete_ticket_messages(context, tid)
    except Exception:
        pass

    # ================= FINAL ADMIN MSG ================= #

    user = update.effective_user

    admin_name = (
        f"@{user.username}"
        if user.username
        else user.first_name.replace("_", "\\_")
    )

    final_text = f"""🚫 *TICKET MARKED FAKE*

👤 User: @{user.username if user.username else user.first_name}
👤 Checked By: {admin_name}
🎫 Ticket ID: `{tid}`
📌 Issue: {issue}
"""

    # ✅ Dynamic fields (INSIDE FUNCTION)
    if data.get("mobile"):
        final_text += f"\n📱 Mobile: `{data['mobile']}`"

    if data.get("amount"):
        final_text += f"\n💰 Amount: ₹{data['amount']}"

    if data.get("utr"):
        final_text += f"\n💳 UTR: `{data['utr']}`"

    if data.get("time"):
        final_text += f"\n🕒 Time: {data['time']}"

    if data.get("acc"):
        final_text += f"\n🏦 Account: `{data['acc']}`"

    if data.get("ifsc"):
        final_text += f"\n🏧 IFSC: `{data['ifsc']}`"

    if data.get("pass"):
        final_text += f"\n🔐 Password: `{data['pass']}`"

    if data.get("desc"):
        final_text += f"\n📝 Description:\n{data['desc']}"

    final_text += "\n\n🔴 Status: CLOSED"

    # ================= SEND MESSAGE ================= #

    final_msg = await update.message.chat.send_message(
        text=final_text,
        parse_mode="Markdown"
    )

    # ================= PIN MESSAGE ================= #

    try:
        await final_msg.pin()
    except Exception:
        pass

    # ================= USER NOTIFY ================= #

    await context.bot.send_message(
        chat_id=user_id,
        text=(
            f"❌ Your ticket #{tid} was marked as FAKE / INVALID.\n"
            f"If you think this is a mistake, contact support."
        )
    )



def main():

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv = ConversationHandler(

        entry_points=[CommandHandler("start", start)],

        states={

            # ---------------- MENU ----------------
            MENU: [
                CallbackQueryHandler(deposit, pattern="deposit"),
                CallbackQueryHandler(login, pattern="login"),
                CallbackQueryHandler(withdraw, pattern="withdraw"),
                CallbackQueryHandler(match, pattern="match"),
                CallbackQueryHandler(bank, pattern="bank"),
                CallbackQueryHandler(bug, pattern="bug"),
                CallbackQueryHandler(suggest_start, pattern="suggest"),
                CallbackQueryHandler(promote_app, pattern="promo"),
            ],

            # ---------------- DEPOSIT ----------------
            DEP_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, dep_time)
            ],
            DEP_UTR: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, dep_utr)
            ],
            DEP_AMT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, dep_amt)
            ],
            DEP_IMG: [
                MessageHandler(filters.PHOTO, dep_img)
            ],
            DEP_PDF: [
                MessageHandler(filters.Document.ALL, dep_pdf)
            ],
            DEP_PASS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, dep_pass)
            ],
            DEP_MOBILE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, dep_mobile)
            ],

            # ---------------- LOGIN ----------------
            LOGIN_IMG: [
                MessageHandler(filters.PHOTO, login_img)
            ],
            LOGIN_DESC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, login_desc)
            ],

            # ---------------- WITHDRAW ----------------
            WD_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, wd_time)
            ],
            WD_IMG: [
                MessageHandler(filters.PHOTO, wd_img)
            ],
            WD_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, wd_id)
            ],

            # ---------------- MATCH ----------------
            MATCH_MOBILE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, match_mobile)
            ],
            MATCH_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, match_name)
            ],
            MATCH_DESC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, match_desc)
            ],

            # ---------------- BANK ----------------
            BANK_MOBILE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bank_mobile)
            ],
            BANK_ACC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bank_acc)
            ],
            BANK_IFSC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bank_ifsc)
            ],

            # ---------------- BUG ----------------
            BUG_DESC: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, bug_desc)
            ],
            BUG_IMG: [
                MessageHandler(filters.PHOTO, bug_img)
            ],

            # ---------------- PREVIEW ----------------
            PREVIEW: [
                CallbackQueryHandler(preview_handler)
            ],

            # ---------------- SUGGESTION ----------------
            SUGGESTION_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_suggestion)
            ],

            # ---------------- CONFIRM ----------------
            CONFIRM: [
                CallbackQueryHandler(submit)
            ],
        },

        fallbacks=[CommandHandler("start", start)],
        allow_reentry=True
    )

    # Add handlers
    app.add_handler(conv)
    app.add_handler(CommandHandler("solve", solve_cmd))
    app.add_handler(CommandHandler("fake", fake_cmd))

    app.add_handler(
        CallbackQueryHandler(admin_action, pattern="^(solve|fake|custom)_")
    )

    app.add_handler(
        MessageHandler(filters.TEXT & filters.REPLY, admin_reply)
    )

    print("🤖 Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()




