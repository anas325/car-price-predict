import requests


BOT_TOKEN = '8190411919:AAFl3Y8LG-mX1Ir8T4mCEFsNjtMhuAic2sU'
CHAT_ID = '7570412905'

def send_telegram_notification(message):
    url = f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage'
    
    params = {
        'chat_id': CHAT_ID,
        'text': message
    }
    
    response = requests.post(url, params=params)
    
    if response.status_code == 200:
        print("Message sent successfully!")
    else:
        print(f"Failed to send message: {response.status_code}")
        print(response.text)


def get_latest_message():
    url = f'https://api.telegram.org/bot{BOT_TOKEN}/getUpdates'
    
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        if 'result' in data and len(data['result']) > 0:
            latest_message = data['result'][-1]['message']
            return (latest_message.get('text', None),
                    latest_message.get('message_id', None))
        else:
            print("No messages found.")
            return None
    else:
        print(f"Failed to fetch updates: {response.status_code}")
        print(response.text)
        return None


if __name__ == "__main__":
    print(get_latest_message())