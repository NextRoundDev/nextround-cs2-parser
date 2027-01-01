![CS2 Demo Parser от NextRound Dev](docs/dev-preview.png)

[English](README.md) · [Пример раунда](examples/quickstart.ipynb) · [Пример JSON](examples/match.json) · [Релизы](https://github.com/NextRoundDev/nextround-cs2-parser/releases)

# CS2 Demo Parser от NextRound Dev

**[NextRound Dev](https://github.com/NextRoundDev)** объединяет открытые инструменты команды [NextRound](https://nextroundai.ru/) для разработчиков, которые работают с данными CS2.

**[Открыть демку прямо в браузере ↗](https://nextrounddev.github.io/nextround-cs2-parser/)** · [Скачать Python-пакет](https://github.com/NextRoundDev/nextround-cs2-parser/releases/latest) · [Как выгрузить демку FACEIT в CSV и JSON](https://nextrounddev.github.io/nextround-cs2-parser/faceit-demo-to-csv-ru.html)

Попробуйте вымышленный раунд 2 на 2 или выберите свою запись. Сразу доступны таблица игроков, раунды, убийства, бомба и гранаты. Браузер обрабатывает файл локально и поддерживает `.dem`, `.dem.zst` и `.dem.gz` до 512 МиБ после распаковки. В браузере список игроков строится по событиям. Для полного состава, ZIP и больших файлов используйте Python.

Если парсер пригодился, поставьте звезду на GitHub, чтобы легко найти его снова.

Локально разбирает демозаписи Counter-Strike 2 и экспортирует раунды и игровые события в JSON или CSV. Поддерживает Python 3.10 и новее. Обработка выполняется на компьютере, аккаунт и API-ключ не нужны.

[![Tests](https://github.com/NextRoundDev/nextround-cs2-parser/actions/workflows/tests.yml/badge.svg)](https://github.com/NextRoundDev/nextround-cs2-parser/actions/workflows/tests.yml)

Спасибо [LaihoE](https://github.com/LaihoE) и участникам [demoparser2](https://github.com/LaihoE/demoparser). Их библиотека декодирует демозапись CS2 и извлекает игровые события. Наш парсер добавляет чтение архивов, группировку событий по раундам и экспорт результатов в JSON и CSV.

[Как собрать свежий декодер LaihoE из исходников](docs/upstream.md). Это дополнительный вариант для Python 3.11. Для обычной установки Rust не требуется.

[Как разобрать демку FACEIT и открыть CSV в Excel](docs/faceit-demo-to-csv.ru.md) · [Таблица убийств](examples/tables/kills.csv) · [Первый килл после плента](examples/post_plant.py)

## Установка

Установите Python 3.10 или новее. Нужна платформа, для которой доступна сборка [demoparser2](https://pypi.org/project/demoparser2/#files).

```sh
python -m pip install https://github.com/NextRoundDev/nextround-cs2-parser/releases/download/v0.2.0/nextround_cs2_parser-0.2.0-py3-none-any.whl
```

## Быстрый запуск

```sh
nextround-cs2 match.dem.zst --json match.json --csv tables
```

JSON и CSV можно не указывать. Тогда команда выведет краткую сводку. Также доступен запуск через `python -m nextround_cs2`.

## Статистика игроков и пакетный разбор

```sh
nextround-cs2 match.dem.zst --scoreboard
nextround-cs2 --batch demos --out results
```

Первая команда выводит убийства, ассисты, смерти, K/D и процент убийств в голову. Убийства союзников учитываются, самоубийства и смерти от окружения добавляют только смерть. Если делитель равен нулю, выводится прочерк.

Вторая команда читает файлы прямо из папки `demos`, без вложенных папок. Для каждой демки создаётся каталог вида `results/match.dem.zst/` с файлами `scoreboard.csv`, `match.json` и пятью CSV в `tables/`. Входной и выходной каталоги должны быть раздельными. Если папка результата уже существует, разбор останавливается до записи. Ошибка чтения одного файла не мешает обработке остальных, команда вернёт код 1.

## Python API

```python
from nextround_cs2 import parse_demo

match = parse_demo("match.dem.zst")
print(match.map_name, len(match.players), len(match.rounds))
print(match.scoreboard())
match.export_scoreboard("scoreboard.csv")

for event in match.bombs:
    if event["event"] == "bomb_defused":
        print(event["round"], event["tick"], event["user_name"])

match.export_json("match.json")
match.export_csv("tables")
```

## Что произошло после установки бомбы?

В [вымышленном раунде 2 на 2](examples/quickstart.ipynb) Finch бросил дым, выиграл последнюю дуэль и обезвредил бомбу. [Исходный JSON](examples/match.json) можно посмотреть прямо на GitHub.

| Тик | Событие | Игрок |
| ---: | --- | --- |
| 3 648 | Установка бомбы | Echo |
| 4 160 | Раскрылся дым | Finch |
| 4 576 | Убийство из M4A1 | Finch → Echo |
| 5 184 | Бомба обезврежена | Finch |

## Что входит в результат

JSON содержит название карты и пять таблиц. CSV сохраняет каждую таблицу в отдельный файл.

| Таблица | Содержимое |
| --- | --- |
| `players` | Имена, SteamID в виде строк и номера команд из списка игроков |
| `rounds` | Номер раунда, тики начала и результата, победившая сторона T или CT и причина завершения |
| `kills` | События смерти, включая смерти от окружения и самоубийства. Для жертвы, атакующего и ассистента, а также оружия и попаданий в голову указываются доступные поля |
| `bombs` | Установка и обезвреживание бомбы, взрывы, игрок и плент |
| `grenades` | Взрывы HE и флешек, появление дыма, молотова и декоя, координаты при наличии |

CSV-экспорт добавляет апостроф к тексту, который может быть воспринят как формула в таблицах. JSON сохраняет исходные имена. В результатах могут находиться имена игроков и SteamID. Проверьте файлы, прежде чем отправлять или публиковать их.

## Поддерживаемые демо

Входной файл может быть `.dem`, `.dem.gz`, `.dem.zst` или ZIP-архивом ровно с одной такой записью. Максимальный размер входного файла, содержимого ZIP и распакованной демозаписи по умолчанию составляет 2 ГиБ. Лимит можно изменить через `parse_demo(path, max_bytes=...)`. Для распаковки нужно свободное место во временной папке.

Парсер рассчитан на соревновательные матчи CS2. Он пропускает разминку, если она помечена в демо, учитывает перезапущенные раунды и требует события начала раунда и его результата. События на тике результата и после него относятся к этому раунду до начала следующего. Если запись неполная, в ней отсутствуют нужные маркеры, несколько матчей или нестандартные правила, результат может быть неполным или разбор завершится ошибкой. Проверка заголовка и размера не гарантирует, что файл безопасен или полон. Используйте демозаписи из доверенных источников.

## Лицензия

Пакет распространяется по лицензии [MIT](LICENSE). Зависимости сохраняют собственные лицензии.

## Разработка

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Тесты используют вымышленные данные. Не прикладывайте личные демозаписи к публичным сообщениям об ошибках.

