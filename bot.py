import os
import telebot
from qureo_solver import QureoSolver
from culture_solver import FinancialCultureSolver

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing!")

bot = telebot.TeleBot(BOT_TOKEN)


@bot.message_handler(commands=["start"])
def send_welcome(message):
    bot.reply_to(
        message,
        "أهلاً بك يا أحمد! البوت شغال بنجاح على السحابة.\n"
        "ابعت كود الطالب والباسورد بالشكل ده:\n"
        "`كود_الطالب الباسورد`",
        parse_mode="Markdown",
    )


@bot.message_handler(func=lambda m: True)
def handle_message(message):
    parts = (message.text or "").strip().split()
    if len(parts) < 2:
        bot.reply_to(message, "من فضلك ابعت: `كود_الطالب الباسورد`", parse_mode="Markdown")
        return

    student_code, password = parts[0], parts[1]

    # 1) تشغيل مهمة الجلسة / Qureo الأساسية
    solver = QureoSolver(student_code, password)
    result = solver.solve_task()
    bot.reply_to(message, result.get("message", "تمت المعالجة"))

    # 2) تشغيل وحدة فصول الثقافة المالية تلقائياً
    bot.send_message(message.chat.id, "⏳ جاري بدء تشغيل فصول الثقافة المالية...")
    culture_solver = FinancialCultureSolver(student_code, password)
    culture_report = culture_solver.run_all_chapters()
    bot.send_message(message.chat.id, culture_report)


if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
