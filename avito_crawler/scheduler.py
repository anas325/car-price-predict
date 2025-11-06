import schedule
import time
import subprocess
from datetime import datetime
from bot import send_telegram_notification, get_latest_message
import os

latest_message_id = None
JOB_INTERVAL = 2  # in minutes
jobs_failed = 0
jobs_success = 0


send_telegram_notification("⏲️ scheduler.py is running!\n"
                        f"job interval = {JOB_INTERVAL} minutes.")




def job():
    global jobs_success, jobs_failed
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    output_dir = "data/raw"
    os.makedirs(output_dir, exist_ok=True)
    

    output_file = f"{output_dir}/raw_{timestamp}.csv"

    try:
        subprocess.run(["C:\\_PROJECTS\\car_price_pred\\venv\\Scripts\\scrapy.exe", "crawl", "carSpider", "-o", output_file], check=True)
        print('job')
        jobs_success += 1
        send_telegram_notification(f"✅ Scrapy crawl complete!\nSaved as `{output_file}`\n"
                                f"Next run in {JOB_INTERVAL} mins."
                                f"\n\nTotal jobs done: {jobs_success + jobs_failed}.\n"
                                f"Success: {jobs_success} "
                                f"({int(jobs_success / (jobs_success + jobs_failed)*100) if not (jobs_success + jobs_failed) == 0 else 'NA'}%)\n"
                                )
    except subprocess.CalledProcessError as e:
        send_telegram_notification(f"❌ Scrapy crawl failed:\n{e}")
        jobs_failed += 1


def test():
    send_telegram_notification("⏲️ scheduler.py is running!")

def check_new_message():
    global latest_message_id
    message, id = get_latest_message()
    if message and id != latest_message_id:
        latest_message_id = id
        if message == "/stop":
            send_telegram_notification("⏹️⏲️ scheduler.py is stopping! 🚦"
                                f"\n\n📊 Total jobs done: {jobs_success + jobs_failed}.\n"
                                f"✅ Success: {jobs_success}\n"
                                f"📈 ({int(jobs_success / (jobs_success + jobs_failed) * 100) if not (jobs_success + jobs_failed) == 0 else 'NA'}%)\n"
                                "👋 Bye!"
                                )
            exit(0)

#schedule.every(JOB_INTERVAL).minutes.do(job)

job()

#while True:
#    schedule.run_pending()
#    time.sleep(1)


