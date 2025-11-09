import json
import os
import requests
import argparse
from pathlib import Path
from time import sleep
from typing import Dict, List


HEADERS = {
    "User-Agent": "sporthive-api-scraper/1.0",
    "Accept": "application/json",
}
LIMIT = 15
WAIT_TIME_SECONDS = 3


def get_races(event_id: str) -> Dict:
    """Fetch races data for a given event ID."""
    races_url = f"https://eventresults-api.sporthive.com/api/events/{event_id}/races"
    response = requests.get(races_url, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def save_event_data(event_id: str, event_data: Dict) -> None:
    """Save event data to a JSON file."""
    os.makedirs(f"events/{event_id}", exist_ok=True)
    with open(f"events/{event_id}/event.json", "w") as f:
        json.dump(event_data["event"], f, indent=2)


def save_race_data(event_id: str, race: Dict) -> None:
    """Save individual race data to a JSON file."""
    race_dir = f"events/{event_id}/races/{race['id']}"
    os.makedirs(race_dir, exist_ok=True)
    with open(f"{race_dir}/race.json", "w") as f:
        json.dump(race, f, indent=2)


def fetch_classifications(event_id: str, race_id: str, num_athletes: int) -> List[Dict]:
    """Fetch all classifications for a race with pagination."""
    classifications = []
    max_offset = (num_athletes + LIMIT - 1) // LIMIT * LIMIT

    print(f"  Fetching classifications for race {race_id} with {num_athletes} athletes with max offset {max_offset}")

    for offset in range(0, max_offset, LIMIT):
        url = (
            f"https://eventresults-api.sporthive.com/api/events/{event_id}"
            f"/races/{race_id}/classifications/search?count={LIMIT}&offset={offset}"
        )

        try:
            response = requests.get(url, headers=HEADERS)
            response.raise_for_status()
            data = response.json()

            if "fullClassifications" not in data:
                print(f"Warning: Unexpected response format at offset {offset}")
                continue

            new_classifications = data["fullClassifications"]
            if not new_classifications:
                break

            classifications.extend(new_classifications)
            print(f"    Fetched {len(new_classifications)} classifications at offset {offset}")

            if offset + LIMIT < max_offset:
                sleep(WAIT_TIME_SECONDS)

        except (requests.RequestException, json.JSONDecodeError) as e:
            print(f"Error fetching data at offset {offset}: {e}")
            raise

    return classifications


def save_classifications(event_id: str, race_id: str, classifications: List[Dict]) -> None:
    """Save classifications to both JSON and Parquet formats."""
    race_dir = f"events/{event_id}/races/{race_id}"

    with open(f"{race_dir}/classifications.json", "w") as f:
        json.dump(classifications, f, indent=2)


def process_event(event_id: str) -> None:
    """Process all data for a given event ID."""
    try:
        print(f"Processing event: {event_id}")
        races_data = get_races(event_id)
        save_event_data(event_id, races_data)

        print(f"Number of races: {len(races_data['races'])}")

        for race in races_data["races"]:
            race_id = str(race['id'])
            print(f"\nProcessing race: {race_id}")

            race_dir = Path(f"events/{event_id}/races/{race_id}")
            race_dir.mkdir(parents=True, exist_ok=True)

            save_race_data(event_id, race)
            num_athletes = race.get('numberOfAthletes', 0)

            if num_athletes > 0:
                classifications = fetch_classifications(event_id, race_id, num_athletes)
                save_classifications(event_id, race_id, classifications)
                print(f"  Successfully saved {len(classifications)} classifications")
            else:
                print("  No athletes in this race")

        print(f"\nSuccessfully processed event: {event_id}")

    except Exception as e:
        print(f"\nError processing event: {e}")
        raise


def main():
    parser = argparse.ArgumentParser(description='Fetch and process Sporthive event data.')
    parser.add_argument('event_id', type=str, help='The Sporthive event ID')
    args = parser.parse_args()

    if not args.event_id:
        parser.error("The event ID is required")

    try:
        process_event(args.event_id)
    except KeyboardInterrupt:
        print("\nScript interrupted by user")
        exit(130)  # Standard exit code for keyboard interrupt
    except Exception as e:
        print(f"\nScript failed: {e}")
        exit(1)

if __name__ == "__main__":
    main()