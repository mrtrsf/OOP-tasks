# UML/ER-діаграми АВПЗ

Це окремий генератор діаграм

## Запуск

```bash
python build_system_diagrams.py
```

Потрібен Python 3.10+; зовнішні бібліотеки не потрібні. Файл `uml_kit.py` має лежати поруч зі скриптом.

Результат створюється у `diagrams_umbrello/`: 11 SVG-файлів та `captions.txt`.

## Як редагувати

У `build_system_diagrams.py` кожен тип діаграми має окрему функцію: `use_cases()`, `application_classes()`, `sequence_submission()`, `activity_checking()`, `attempt_states()`, `er_learning_content()` тощо.

Основні примітиви:

- `d.klass(x, y, ...)` — клас із секціями назви, атрибутів та операцій;
- `d.edge(a, b, ...)` — асоціація, залежність, узагальнення, композиція або агрегація;
- `d.box()`, `d.diamond()`, `d.start()`, `d.end()` — елементи діаграми діяльності;
- `d.state()` — стан об'єкта;
- `d.actor()`, `d.use_case()`, `d.boundary()` — Use Case;
- `d.entity()` — сутність ER-моделі;
- `d.component()`, `d.device()` — компонентна та deployment-нотація;
- `d.note()` і `note_anchor()` — примітка та її пунктирний якір.

Змінюйте координати та написи в тілі відповідної функції. Повторно запустіть генератор, щоб оновити SVG і підписи.

Детальні правила та значення символів зібрані в `NOTATION.md` UML Modeller.
