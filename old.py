import json
from icalendar import Calendar, Event, vText
from datetime import datetime, timedelta
import pytz

# Чтение JSON файла
with open('personal.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Создание календаря
cal = Calendar()
cal.add('prodid', '-//Schedule Converter//mxm.dk//')
cal.add('version', '2.0')

# Московский часовой пояс (UTC+3)
moscow_tz = pytz.timezone('Europe/Moscow')

for day in data['data']:
    date_str = day['date']
    for lesson in day['lessons']:
        event = Event()
        
        # Формирование времени начала и окончания
        start_time = datetime.strptime(
            f"{date_str} {lesson['time_start']}", 
            '%Y-%m-%d %H:%M'
        ).replace(tzinfo=moscow_tz)
        
        end_time = datetime.strptime(
            f"{date_str} {lesson['time_end']}", 
            '%Y-%m-%d %H:%M'
        ).replace(tzinfo=moscow_tz)
        
        event.add('dtstart', start_time)
        event.add('dtend', end_time)
        
        # Название события
        subject = lesson['subject']
        work_type = lesson['work_type']
        event.add('summary', f"{subject} - {work_type}")
        
        # Местоположение
        location = ''
        if lesson['room']:
            location = f"Аудитория {lesson['room']}"
        elif lesson['zoom_url']:
            location = lesson['zoom_url']
        event.add('location', vText(location))
        
        # Описание с дополнительной информацией
        description = f"Преподаватель: {lesson['teacher_name']}\nГруппа: {lesson['group']}"
        if lesson['note']:
            description += f"\nПримечание: {lesson['note']}"
        event.add('description', description)
        
        cal.add_component(event)

# Сохранение в файл
with open('schedule.ics', 'wb') as f:
    f.write(cal.to_ical())