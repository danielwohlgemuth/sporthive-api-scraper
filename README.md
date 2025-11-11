# Sporthive API Scraper

Scrapes Sporthive API for event data and stores it in JSON files.

## Overview

The scraper is split into three main parts:

- [scrape-event.py](scrape-event.py): Scrapes an event from the Sporthive API and stores it in a JSON files.
- [analyze-event-race.py](analyze-event-race.py): Generates a distribution chart comparing race times between male and female participants, along with the combined results.
- [interactive-analyzer.py](interactive-analyzer.py): Interactive analyzer app that allows you to analyze the data in a more interactive way.

![Corrida Teletón Itaú 2025 - 5K](/assets/corrida-teletón-itaú-2025-5k.png)

![Interactive Analyzer](/assets/interactive-analyzer.png)

## Pre-requisites
- [uv](https://docs.astral.sh/uv/)
- [Anaconda](https://www.anaconda.com/download) (Optional, to run jupyter notebooks)

## Usage

### Scrape event

```bash
uv run scrape-event.py <event_id>
```

### Analyze event race

```bash
uv run analyze-event-race.py <event_id> --race_id <race_id>
```

### Interactive analyzer

```bash
uv run interactive-analyzer.py
```

Note:
- The `--race_id` argument is optional. If not provided, it defaults to `1`.
- The [event-name-mapping.json](event-name-mapping.json) file is used to replace the event name provided by the API with a more meaningful name and is optional.