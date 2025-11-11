import json
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MultipleLocator

class MinimalToolbar(NavigationToolbar2Tk):
    toolitems = [t for t in NavigationToolbar2Tk.toolitems if t[0] == 'Save']

class EventAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sporthive Event Analyzer")
        self.current_races = []
        self.all_athletes = []
        self.current_athletes = []
        self.current_classifications = []
        self.athlete_lines = []

        self._load_event_mappings()
        self._setup_ui()
        self._load_events()

    def _load_event_mappings(self):
        self.event_mapping = {}
        mapping_path = Path("event-name-mapping.json")
        if mapping_path.exists():
            with open(mapping_path, 'r', encoding='utf-8') as f:
                self.event_mapping = json.load(f)

    def _setup_ui(self):
        self.main_frame = ttk.Frame(self.root, padding="20")
        self.main_frame.grid(row=0, column=0, sticky=tk.NSEW)

        self._setup_event_selection()
        self._setup_race_selection()
        self._setup_athlete_selection()
        self._setup_plot_frame()

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)

    def _setup_event_selection(self):
        ttk.Label(self.main_frame, text="Select an event:").grid(column=0, row=0, sticky=tk.W)
        self.event_var = tk.StringVar()
        self.event_combobox = ttk.Combobox(
            self.main_frame,
            textvariable=self.event_var,
            width=50,
            state='readonly'
        )
        self.event_combobox.bind('<<ComboboxSelected>>', self.on_event_selected)
        self.event_combobox.grid(column=0, row=1, sticky=tk.EW)

    def _setup_race_selection(self):
        self.race_label = ttk.Label(self.main_frame, text="Select a distance:")
        self.race_var = tk.StringVar()
        self.race_combobox = ttk.Combobox(
            self.main_frame,
            textvariable=self.race_var,
            width=50,
            state='disabled'
        )
        self.race_combobox.bind('<<ComboboxSelected>>', self.on_race_selected)

    def _setup_athlete_selection(self):
        self.athlete_search_label = ttk.Label(self.main_frame, text="Filter athlete by name or bib:")

        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', self.filter_athletes)
        self.search_entry = ttk.Entry(
            self.main_frame,
            textvariable=self.search_var,
            width=50,
            state='disabled'
        )

        self.athlete_label = ttk.Label(self.main_frame, text="Select an athlete:")
        self.athlete_var = tk.StringVar()
        self.athlete_combobox = ttk.Combobox(
            self.main_frame,
            textvariable=self.athlete_var,
            width=50,
            state='disabled'
        )
        self.athlete_combobox.bind('<<ComboboxSelected>>', self.on_athlete_selected)

    def _setup_plot_frame(self):
        self.plot_frame = ttk.Frame(self.main_frame)

    def _load_events(self):
        events_dir = Path("events")
        if not events_dir.exists():
            return []

        events = []
        for event_dir in events_dir.iterdir():
            if not event_dir.is_dir():
                continue

            event_file = event_dir / "event.json"
            if not event_file.exists():
                continue

            try:
                with open(event_file, 'r', encoding='utf-8') as f:
                    event_data = json.load(f)

                event_id = event_data.get('id', '')
                name = self.event_mapping.get(event_id, event_data.get('name', 'Unknown Event'))

                events.append({
                    'id': event_id,
                    'name': name,
                    'date': event_data.get('date', ''),
                    'path': str(event_dir)
                })
            except Exception as e:
                print(f"Error loading {event_file}: {e}")

        events.sort(key=lambda x: x.get('date', ''), reverse=True)
        self.events = events
        self.event_combobox['values'] = [e['name'] for e in events]
        return events

    def _get_stats(self, times):
        if not times:
            return (None, None, None, 0)
        min_time = min(times)
        avg_time = sum(times) / len(times)
        max_time = max(times)
        return (min_time, avg_time, max_time, len(times))


    def _format_seconds(self, x, _):
        x = int(x)
        hours = x // 3600
        minutes = (x % 3600) // 60
        seconds = x % 60
        return f"{hours}:{minutes:02d}:{seconds:02d}" if hours > 0 else f"{minutes}:{seconds:02d}"

    def load_races(self, event_dir):
        races_dir = Path(event_dir) / "races"
        races = []

        if not races_dir.exists() or not races_dir.is_dir():
            print(f"No races directory found in {event_dir}")
            return races

        try:
            race_dirs = [d for d in races_dir.iterdir() if d.is_dir()]

            for race_dir in race_dirs:
                race_file = race_dir / "race.json"
                if race_file.exists():
                    try:
                        with open(race_file, 'r', encoding='utf-8') as f:
                            race_data = json.load(f)
                            races.append({
                                'id': race_data.get('id', ''),
                                'name': race_data.get('name', f"Race {race_dir.name}"),
                                'distance': race_data.get('distanceInMeter', 0),
                                'display_distance': race_data.get('displayDistance', ''),
                                'date': race_data.get('date', ''),
                                'num_athletes': race_data.get('numberOfAthletes', 0),
                                'path': str(race_dir)
                            })
                    except Exception as e:
                        print(f"Error loading race file {race_file}: {e}")

            races.sort(key=lambda x: int(x['id']) if x['id'].isdigit() else float('inf'))

        except Exception as e:
            print(f"Error loading races from {races_dir}: {e}")

        return races

    def on_event_selected(self, _):
        selected_name = self.event_var.get()
        if not selected_name:
            return

        selected_event = next((e for e in self.events if e['name'] == selected_name), None)
        if selected_event:
            self.race_label.grid(column=0, row=2, sticky=tk.W, pady=(10, 0))
            self.race_combobox.grid(column=0, row=3, sticky=(tk.W, tk.E))

            self.athlete_search_label.grid_remove()
            self.search_entry.grid_remove()
            self.athlete_label.grid_remove()
            self.athlete_combobox.grid_remove()

            self.search_entry['state'] = 'disabled'
            self.athlete_combobox['state'] = 'disabled'

            self.clear_plot()

            races = self.load_races(selected_event['path'])

            race_names = []
            for race in races:
                race_names.append(race['name'])
            self.current_races = races

            self.race_combobox['values'] = race_names
            self.race_var.set('')
            self.race_combobox['state'] = 'readonly' if race_names else 'disabled'
        else:
            self.race_label.grid_remove()
            self.race_combobox.grid_remove()
            self.athlete_search_label.grid_remove()
            self.search_entry.grid_remove()
            self.athlete_label.grid_remove()
            self.athlete_combobox.grid_remove()
            self.search_entry['state'] = 'disabled'
            self.athlete_combobox['state'] = 'disabled'
            self.clear_plot()

    def on_race_selected(self, event=None):
        selected_race_name = self.race_var.get()
        selected_name = self.event_var.get()

        if not selected_race_name or not selected_name:
            return

        selected_race = next(
            (r for r in self.current_races
             if r['name'] in selected_race_name),
            None
        )

        if selected_race:
            self.athlete_search_label.grid(column=0, row=4, sticky=tk.W, pady=(10, 0))
            self.search_entry.grid(column=0, row=5, sticky=(tk.W, tk.E))
            self.athlete_label.grid(column=0, row=6, sticky=tk.W, pady=(10, 0))
            self.athlete_combobox.grid(column=0, row=7, sticky=(tk.W, tk.E))

            self.search_entry['state'] = 'normal'
            self.athlete_combobox['state'] = 'readonly'

            self.analyze_race(selected_name, selected_race)
        else:
            self.athlete_search_label.grid_remove()
            self.search_entry.grid_remove()
            self.athlete_label.grid_remove()
            self.athlete_combobox.grid_remove()
            self.search_entry['state'] = 'disabled'
            self.athlete_combobox['state'] = 'disabled'
            self.clear_plot()

    def process_classifications(self, classifications):
        all_times = []
        male_times = []
        female_times = []

        for entry in classifications:
            time_in_sec = entry.get('classification', {}).get('gunTimeInSec', '')
            if not time_in_sec:
                continue

            try:
                total_seconds = time_in_sec
                all_times.append(total_seconds)
                if entry.get('classification', {}).get('gender') == 1:
                    male_times.append(total_seconds)
                elif entry.get('classification', {}).get('gender') == 2:
                    female_times.append(total_seconds)

            except (ValueError, AttributeError):
                continue

        return all_times, male_times, female_times

    def filter_athletes(self, *args):
        if not hasattr(self, 'search_var') or not hasattr(self, 'athlete_combobox'):
            return

        search_term = self.search_var.get().strip().lower()

        if not hasattr(self, 'all_athletes') or not self.all_athletes:
            self.athlete_combobox['values'] = []
            return

        if not search_term:
            self.current_athletes = self.all_athletes
        else:
            self.current_athletes = [
                a for a in self.all_athletes
                if (search_term in a['name'].lower() or
                    search_term in str(a['bib']).lower())
            ]

        self.athlete_combobox['values'] = [f"{a['bib']} - {a['name']}" for a in self.current_athletes]
        self.athlete_combobox['state'] = 'readonly' if self.current_athletes else 'disabled'

    def on_athlete_selected(self, event=None):
        if not self.athlete_var.get() or not self.current_athletes:
            return

        selected_athlete = self.current_athletes[self.athlete_combobox.current()]
        self.highlight_athlete_time(selected_athlete['time'])

    def highlight_athlete_time(self, time_sec):
        try:
            selected_race = next(
                (r for r in self.current_races
                 if r['name'] in self.race_var.get()),
                None
            )
            self.create_plot(self.event_var.get(), selected_race, self.classifications)

            line = self.ax1.axhline(y=time_sec, color='red', linestyle='--', alpha=0.7)
            self.athlete_lines.append(line)

            if hasattr(self, 'canvas'):
                self.canvas.draw_idle()
        except Exception as e:
            print(f"Error highlighting athlete time: {e}")

    def analyze_race(self, event_name, race):
        try:
            if hasattr(self, 'search_var'):
                self.search_var.set('')
            if hasattr(self, 'athlete_var'):
                self.athlete_var.set('')
            self.all_athletes = []
            self.current_athletes = []
            if hasattr(self, 'athlete_combobox'):
                self.athlete_combobox['values'] = []

            classifications_file = Path(race['path']) / 'classifications.json'
            if not classifications_file.exists():
                return

            with open(classifications_file, 'r', encoding='utf-8') as f:
                self.classifications = json.load(f)

            self.process_athlete_data(self.classifications)

            self.create_plot(event_name, race, self.classifications)

        except Exception as e:
            print(f"Error in analyze_race: {e}")

    def process_athlete_data(self, classifications):
        """Process athlete data from classifications."""
        self.all_athletes = []
        for entry in classifications:
            athlete = entry.get('classification', {})
            if athlete:
                self.all_athletes.append({
                    'name': athlete.get('name', 'Unknown'),
                    'bib': athlete.get('bib', ''),
                    'time': athlete.get('gunTimeInSec', 0),
                    'gender': athlete.get('gender', 0)
                })

        self.all_athletes.sort(key=lambda x: str(x['name']))
        self.current_athletes = self.all_athletes.copy()

        if hasattr(self, 'athlete_combobox'):
            self.athlete_combobox['values'] = [f"{a['bib']} - {a['name']}" for a in self.current_athletes]
            self.athlete_combobox['state'] = 'readonly' if self.current_athletes else 'disabled'

    def clear_plot(self):
        """Clear the current plot."""
        for widget in self.plot_frame.winfo_children():
            widget.destroy()
        if hasattr(self, 'canvas'):
            self.canvas.get_tk_widget().destroy()
            del self.canvas
        if hasattr(self, 'fig'):
            del self.fig

    def create_plot(self, event_name, race, classifications):
        all_times, male_times, female_times = self.process_classifications(classifications)

        if not all_times:
            return

        self.clear_plot()

        if hasattr(self, 'fig') and hasattr(self.fig, 'clear'):
            self.fig.clear()
        self.fig = Figure(figsize=(10, 4))
        gs = self.fig.add_gridspec(1, 2, width_ratios=[2, 1])
        self.ax1 = self.fig.add_subplot(gs[0])

        if all_times and male_times and female_times:
            self.ax1.violinplot([all_times, male_times, female_times], showmeans=True, showmedians=False)
            self.ax1.set_title(f"{event_name} - {race['name']}")

            self.ax1.yaxis.set_major_formatter(FuncFormatter(self._format_seconds))
            locator = 300
            if race['distance'] > 30000:
                locator = 1200
            elif race['distance'] > 10000:
                locator = 600
            self.ax1.yaxis.set_major_locator(MultipleLocator(locator))
            self.ax1.yaxis.grid(True)
            self.ax1.set_xticks(
                [y + 1 for y in range(3)],
                labels=[f'All ({len(all_times)})', f'Male ({len(male_times)})', f'Female ({len(female_times)})']
            )
            self.ax1.set_xlabel('Gender')
            self.ax1.set_ylabel('Run Time')

            ax2 = self.fig.add_subplot(gs[1])
            ax2.axis('off')

            all_stats = self._get_stats(all_times)
            male_stats = self._get_stats(male_times)
            female_stats = self._get_stats(female_times)

            selected_time = None
            selected_name = None
            if hasattr(self, 'athlete_var') and self.athlete_var.get() and self.current_athletes:
                selected_athlete = self.current_athletes[self.athlete_combobox.current()]
                selected_time = selected_athlete['time']
                selected_name = selected_athlete['name']

            columns = ['All', 'Male', 'Female']

            rows = ['Max', 'Avg', 'Min']
            cell_text = [
                [self._format_seconds(stat[2], None) if stat[2] is not None else '-' for stat in [all_stats, male_stats, female_stats]],
                [self._format_seconds(stat[1], None) if stat[1] is not None else '-' for stat in [all_stats, male_stats, female_stats]],
                [self._format_seconds(stat[0], None) if stat[0] is not None else '-' for stat in [all_stats, male_stats, female_stats]]
            ]

            if selected_time is not None:
                avg_time = all_stats[1] if all_stats[1] is not None else float('inf')
                if selected_time < avg_time:
                    rows.insert(2, selected_name)
                    cell_text.insert(2, [
                        self._format_seconds(selected_time, None) if all_stats[3] > 0 else '-',
                        self._format_seconds(selected_time, None) if male_stats[3] > 0 and selected_athlete['gender'] == 1 else '-',
                        self._format_seconds(selected_time, None) if female_stats[3] > 0 and selected_athlete['gender'] == 2 else '-'
                    ])
                else:
                    rows.insert(1, selected_name)
                    cell_text.insert(1, [
                        self._format_seconds(selected_time, None) if all_stats[3] > 0 else '-',
                        self._format_seconds(selected_time, None) if male_stats[3] > 0 and selected_athlete['gender'] == 1 else '-',
                        self._format_seconds(selected_time, None) if female_stats[3] > 0 and selected_athlete['gender'] == 2 else '-'
                    ])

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

            self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
            self.canvas.draw()
            self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

            toolbar = MinimalToolbar(self.canvas, self.plot_frame, pack_toolbar=False)
            toolbar.update()
            toolbar.pack(side=tk.BOTTOM, fill=tk.X)

            self.plot_frame.grid(column=0, row=8, columnspan=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=20)

            self.fig.tight_layout()


def main():
    root = tk.Tk()
    root.focus_force()
    app = EventAnalyzerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()