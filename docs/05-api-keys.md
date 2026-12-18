# Подключения

Секреты хранит среда запуска. Локальные команды читают переменные окружения. GitHub Actions читает секреты нового репозитория. Вводить значения в чат, файлы проекта и команды в истории терминала нельзя.

| Имя | Назначение |
| --- | --- |
| LUMEAN_API_KEY | Lumean, голос Иван Назаров. Права templates.read, orders.read, orders.write, orders.download |
| GEMINI_API_KEY и GEMINI_API_KEY_2 | Резерв Gemini TTS с согласия пользователя |
| R2_ACCOUNT_ID или R2_ENDPOINT | Идентификатор Cloudflare или полный адрес S3 API |
| R2_ACCESS_KEY_ID и R2_SECRET_ACCESS_KEY | Чтение и запись объектов R2 |
| R2_BUCKET | Бакет фильма, требуется также просмотр списка объектов |

`python3 ocean.py doctor` показывает наличие переменных в текущей среде. Ручной workflow Production readiness проверяет наличие настроек в GitHub, TypeScript и тесты без платных заказов. Наличие ключа ещё требует проверки реальным запросом.

## Основной путь

Запусти voice и align по инструкции [производства](01-pipeline.md). Режим по умолчанию использует Lumean. Существующий WAV со штампом текста и провайдера используется повторно. При изменении реплик сохрани старые результаты в архив за пределами chNN, оставь в voice только новый voice.txt и запусти заново.

## Озвучка через Actions

Если голос настроен на GitHub, а в рабочей среде отсутствует ключ или WhisperX, сохрани текст в ветке фильма и запусти в ней [voice.yml](../.github/workflows/voice.yml). Укажи свой slug и двухзначный номер главы.

```bash
gh workflow run voice.yml --ref film/whales -f project=whales -f chapter=01 -f provider=lumean
gh run list --workflow voice.yml --branch film/whales
gh run watch RUN_ID --exit-status
gh run download RUN_ID -n voice-whales-01 -D .cache/voice-whales-01
```

Сверь загруженный voice.txt с локальным через cmp. Скопируй WAV и JSON из артефакта в projects/whales/ch01/voice/. Если выравнивание прервалось, забери audio-whales-01 и продолжи с align локально. Не повторяй платную озвучку при наличии готового файла.

## Хранилище

backup, restore и deliver работают в среде агента с переменными R2. Архивы по контрольным суммам лежат под ocean-full-production/<slug>/. В Git хранится media.json. Финал и youtube.txt попадают в датированную папку корня бакета через video/scripts/upload_r2.py. Скрипт выбирает последнюю дату плюс два дня, для пустого бакета берёт сегодня. Для повторной выдачи той же версии сохрани delivery.json в ветке проекта. Срок подписанной ссылки семь дней. Ссылку передавай только пользователю.
