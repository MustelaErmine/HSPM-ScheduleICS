from openpyxl import load_workbook
import datetime
from icalendar import Calendar, Event, vText
import pytz
from collections import defaultdict

classes_times = ['8:30-9:55','10:05-11:30','11:40-13:05','13:45-15:10','15:20-16:45','16:55-18:20']

sheet = load_workbook('schedule.xlsx').worksheets[1]

period = ["01.09.2025", "31.12.2025"]

year = 2025

start_with = 0


class Class:
    title: str
    teacher: str    
    type: str
    aud: str
    date0: datetime.date|None = None
    time0: str|None = None
    
    def __repr__(self):
        return f'{self.date0} {self.time0} {self.title} {self.teacher} {self.type}'

class WeekDay:
    classes: list[Class]
    
    def __init__(self):
        self.classes = []
    
    def __repr__(self):
        return '\n'.join(cls.__repr__() for cls in self.classes)
    
    
class Week:
    week_days: list[WeekDay]
    
    def __init__(self):
        self.week_days = []
    
    def __repr__(self):
        return '\n-----\n'.join(weekday.__repr__() for weekday in self.week_days)


concrete = defaultdict(list[Class])
non_concrete: list[Week] = []


def parse_nonconcrete(lesson_str: str) -> Class:
    new_time = None
    if '-' in lesson_str:
        new_time = lesson_str.split(' ')[0]
        lesson_str = ' '.join(lesson_str.split(' ')[1:])
    titlepart = lesson_str.split('(')[0]
    typepart = lesson_str.split('(')[1].split(')')[0]
    teacherpart = lesson_str.split(')')[1]
    
    cls = Class()
    cls.title = titlepart
    cls.teacher = teacherpart
    cls.type = typepart
    cls.time0 = new_time
    
    return cls
    
def parse_concrete(lesson_str: str) -> list[Class]:
    titlepart = lesson_str.split('(')[0]
    typepart = lesson_str.split('(')[1].split(')')[0]
    teacherpart = lesson_str.split(')')[1]
    
    type = typepart.split(' - ')[0]
    dates = typepart.split(' - ')[1].split(',')
    
    classes = []
    
    for date_ in dates:
        cls = Class()
        cls.title = titlepart
        cls.teacher = teacherpart
        cls.type = type
        date_ = date_.strip()
        cls.date0 = datetime.date(year, int(date_.split('.')[1]), int(date_.split('.')[0]))
        
        classes.append(cls)
        
    return classes

def parse_lesson(lesson_str: str, aud: str, tme: datetime.time) -> Class|list[Class]:
    if ' - ' in lesson_str:
        classes = parse_concrete(lesson_str)
        for cls in classes:
            if cls.time0 is None:
                cls.time0 = tme
            cls.aud = aud
        return classes
    else:
        cls = parse_nonconcrete(lesson_str)
        cls.aud = aud
        if cls.time0 is None:
            cls.time0 = tme
        return cls


for _week in range(0, 2):
    week = Week()
    for _weekday in range(0, 6):
        weekday = WeekDay()
        print(_weekday)
        for _lesson in range(0, len(classes_times)):
            
            lesson = sheet.cell(row=2 + _lesson * 2 + _week + _weekday * 6 * 2, column=2)
            print(_lesson, weekday.__hash__())
            if lesson.value and len(lesson.value) > 1:
                aud = sheet.cell(row=2 + _lesson * 2 + _week + _weekday * 6 * 2, column=3).value
                
                lesson = lesson.value
                
                if ';' in lesson:
                    splitted_lessons = lesson.split(';')
                    all_splitted: list[Class] = []
                    for class_day in splitted_lessons:
                        all_splitted.extend(parse_lesson(class_day, aud, classes_times[_lesson]))
                    for class_day in all_splitted:
                        concrete[class_day.date0].append(class_day)
                else:
                    parse = parse_lesson(lesson, aud, classes_times[_lesson])
                    if type(parse) is list:
                        for class_day in parse:
                            concrete[class_day.date0].append(class_day)
                    else:
                        print(parse)
                        weekday.classes.append(parse)
                
        week.week_days.append(weekday)
    non_concrete.append(week)
    
print(concrete)
print(non_concrete)

start_date = datetime.datetime.strptime(period[0], "%d.%m.%Y").date()
end_date = datetime.datetime.strptime(period[1], "%d.%m.%Y").date()

start_week = start_date.isocalendar().week

cal = Calendar()
cal.add('prodid', '-//Schedule Converter//mxm.dk//')
cal.add('version', '2.0')
moscow_tz = pytz.timezone('Europe/Moscow')

for day in range((end_date - start_date).days + 1):
    date = start_date + datetime.timedelta(day)
    
    now_week = ((date.isocalendar().week - start_week) + start_week) % 2
    weekday = date.weekday()
    if non_concrete[now_week].week_days.__len__() <= weekday:
        continue
    class_day = non_concrete[now_week].week_days[weekday]
        
    for cls in class_day.classes:
        event = Event()
        
        start_time = cls.time0.split('-')[0].split(':')
        start_time = datetime.time(int(start_time[0]), int(start_time[1]))
                                   
        end_time = cls.time0.split('-')[1].split(':')
        end_time = datetime.time(int(end_time[0]), int(end_time[1]))
        
        start_time = datetime.datetime.combine(date, start_time)
        end_time = datetime.datetime.combine(date, end_time)
        
        event.add('dtstart', start_time)
        event.add('dtend', end_time)
        
        subject = cls.title
        work_type = cls.type
        event.add('summary', f"{subject} - {work_type}")
        
        event.add('location', vText(cls.aud))
        
        description = f"Преподаватель: {cls.teacher}"
        event.add('description', description)
        
        cal.add_component(event)
    
for key in concrete.keys():
    for cls in concrete[key]:
        date = key
        event = Event()
        
        start_time = cls.time0.split('-')[0].split(':')
        start_time = datetime.time(int(start_time[0]), int(start_time[1]))
                                   
        end_time = cls.time0.split('-')[1].split(':')
        end_time = datetime.time(int(end_time[0]), int(end_time[1]))
        
        start_time = datetime.datetime.combine(date, start_time)
        end_time = datetime.datetime.combine(date, end_time)
        
        event.add('dtstart', start_time)
        event.add('dtend', end_time)
        
        subject = cls.title
        work_type = cls.type
        event.add('summary', f"{subject} - {work_type}")
        
        event.add('location', vText(cls.aud))
        
        description = f"Преподаватель: {cls.teacher}"
        event.add('description', description)
        
        cal.add_component(event)
    
    
with open('schedule.ics', 'wb') as f:
    f.write(cal.to_ical())