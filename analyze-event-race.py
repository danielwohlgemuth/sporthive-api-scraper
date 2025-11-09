import argparse
import json
import sys
import matplotlib.pyplot as plt

from matplotlib.ticker import FuncFormatter, MultipleLocator
from pathlib import Path


def load_event_data(event_id: str, race_id: str) -> tuple[dict, dict, list]:
    """Load event, race, and classifications data from JSON files."""
    event_file = Path(f"events/{event_id}/event.json")
    race_file = Path(f"events/{event_id}/races/{race_id}/race.json")
    classifications_file = Path(f"events/{event_id}/races/{race_id}/classifications.json")

    if not event_file.exists() or not race_file.exists() or not classifications_file.exists():
        raise FileNotFoundError("One or more required data files not found. Please run the scraper first.")

    with open(event_file) as f:
        event = json.load(f)
    with open(race_file) as f:
        race = json.load(f)
    with open(classifications_file) as f:
        classifications = json.load(f)

    return event, race, classifications


def process_classifications(classifications: list) -> tuple[list, list, list]:
    """Process classifications into separate lists by gender."""
    all_times = []
    male_times = []
    female_times = []

    for classification in classifications:
        gun_time_in_sec = classification["classification"]["gunTimeInSec"]
        all_times.append(gun_time_in_sec)
        if classification["classification"]["gender"] == 1:
            male_times.append(gun_time_in_sec)
        else:
            female_times.append(gun_time_in_sec)

    return all_times, male_times, female_times


def create_plot(event: dict, race: dict, all_times: list, male_times: list, female_times: list) -> str:
    """Create and save a violin plot of race times by gender with statistics table."""
    fig = plt.figure(figsize=(12, 5))
    gs = fig.add_gridspec(1, 2, width_ratios=[2, 1])

    ax1 = fig.add_subplot(gs[0])
    ax1.violinplot([all_times, male_times, female_times], showmeans=False, showmedians=True)

    mapping_file = Path("event-name-mapping.json")
    event_name = event['name']
    if mapping_file.exists():
        with open(mapping_file) as f:
            name_mapping = json.load(f)
            event_name = name_mapping.get(event['id'], event_name)

    ax1.set_title(f"{event_name} - {race['name']}")

    def format_seconds(x, _):
        x = int(x)
        hours = x // 3600
        minutes = (x % 3600) // 60
        seconds = x % 60
        return f"{hours}:{minutes:02d}:{seconds:02d}" if hours > 0 else f"{minutes}:{seconds:02d}"

    ax1.yaxis.set_major_formatter(FuncFormatter(format_seconds))
    ax1.yaxis.set_major_locator(MultipleLocator(300))
    ax1.yaxis.grid(True)
    ax1.set_xticks(
        [y + 1 for y in range(3)],
        labels=[f'All ({len(all_times)})', f'Male ({len(male_times)})', f'Female ({len(female_times)})']
    )
    ax1.set_xlabel('Gender')
    ax1.set_ylabel('Run Time')

    ax2 = fig.add_subplot(gs[1])
    ax2.axis('off')

    def get_stats(times):
        if not times:
            return "-", "-", "-"
        min_time = min(times)
        avg_time = sum(times) / len(times)
        max_time = max(times)
        return min_time, avg_time, max_time

    all_stats = get_stats(all_times)
    male_stats = get_stats(male_times)
    female_stats = get_stats(female_times)

    columns = ['All', 'Male', 'Female']
    rows = ['Max', 'Avg', 'Min']
    cell_text = [
        [format_seconds(stat, None) for stat in [all_stats[2], male_stats[2], female_stats[2]]],
        [format_seconds(stat, None) for stat in [all_stats[1], male_stats[1], female_stats[1]]],
        [format_seconds(stat, None) for stat in [all_stats[0], male_stats[0], female_stats[0]]],
    ]

    table = ax2.table(
        cellText=cell_text,
        rowLabels=rows,
        colLabels=columns,
        cellLoc='center',
        loc='center',
        bbox=[0, 0, 1, 1]
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.5)

    plt.subplots_adjust(wspace=0.3)

    output_dir = Path(f"events/{event['id']}/races/{race['id']}")
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_event_name = "".join(c if c.isalnum() or c in ' ._-' else '_' for c in event_name)
    safe_race_name = "".join(c if c.isalnum() or c in ' ._-' else '_' for c in race['name'])
    output_file = output_dir / f"{safe_event_name} - {safe_race_name}.png"

    plt.tight_layout()
    plt.savefig(output_file, bbox_inches='tight')
    plt.close()

    return str(output_file)


def analyze_race(event_id: str, race_id: str) -> str:
    """Main function to analyze race data and generate visualization."""
    try:
        event, race, classifications = load_event_data(event_id, race_id)
        all_times, male_times, female_times = process_classifications(classifications)
        output_file = create_plot(event, race, all_times, male_times, female_times)
        return output_file
    except Exception as e:
        raise RuntimeError(f"Error analyzing race: {e}")


def main():
    parser = argparse.ArgumentParser(description='Analyze Sporthive race data and generate visualizations.')
    parser.add_argument('event_id', type=str, help='The Sporthive event ID')
    parser.add_argument('--race_id', type=str, default='1', help='The race ID to analyze (default: 1)')
    args = parser.parse_args()

    if not args.event_id:
        parser.error("event_id is required")

    try:
        output_file = analyze_race(args.event_id, args.race_id)
        print(f"Successfully generated visualization: {output_file}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
