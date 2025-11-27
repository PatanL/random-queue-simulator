import tkinter as tk
from tkinter import ttk, messagebox
import random
from collections import Counter

# --- CONFIGURATION ---
TIERS = {
    "S": {"val": 10, "color": "#FFD700", "cards": ["Hermit", "Death", "Magician", "Devil", "Fool"]},
    "A": {"val": 7,  "color": "#9370DB", "cards": ["Temperance", "Strength", "Hanged Man"]},
    "B": {"val": 4,  "color": "#87CEEB", "cards": ["Judgement", "Empress", "World", "Sun", "Star", "Moon"]},
    "C": {"val": 1,  "color": "#A9A9A9", "cards": ["Chariot", "Hierophant", "Lovers", "Tower", "Wheel", "High Priestess"]}
}

CARD_MAP = {}
POOL = []
for tier, data in TIERS.items():
    for card in data["cards"]:
        CARD_MAP[card] = {"val": data["val"], "color": data["color"], "tier": tier}
        POOL.append(card)

EMPEROR_EV = 9.6

# Only use S/A Tier Economy/Deck Fix immediately. Hold B/C to block.
INSTANT_USE_CARDS = {"Hermit", "Temperance", "Death"} 

class TimelineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Balatro Strategy Timeline: Strategic Blocking")
        self.root.geometry("1600x950")
        self.root.configure(bg="#1E1E1E")

        self.seed_queue = []
        self.step_index = 0
        self.history_a = []
        self.history_b = []
        self.pack_size = 5
        self.cycle_count = 20 
        
        self.setup_ui()
        self.generate_seed()

    def setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg="#333", pady=10)
        header.pack(fill="x")
        
        tk.Button(header, text="New Seed", command=self.generate_seed, bg="#555", fg="white").pack(side="left", padx=20)
        
        self.lbl_step = tk.Label(header, text="Step: 0", bg="#333", fg="white", font=("Arial", 14, "bold"))
        self.lbl_step.pack(side="left", expand=True)
        
        tk.Button(header, text="< Prev", command=self.prev_step, bg="#444", fg="white", width=10).pack(side="left", padx=5)
        tk.Button(header, text="Next >", command=self.next_step, bg="#444", fg="white", width=10).pack(side="left", padx=5)
        tk.Button(header, text="+50 >>", command=self.jump_step, bg="#555", fg="white", width=10).pack(side="left", padx=20)

        # Main Container
        main_container = tk.Frame(self.root, bg="#1E1E1E")
        main_container.pack(expand=True, fill="both", padx=20, pady=20)

        # Left Side: Timeline
        timeline_frame = tk.Frame(main_container, bg="#1E1E1E")
        timeline_frame.pack(side="left", expand=True, fill="both", padx=(0, 20))

        self.frame_a = self.create_strategy_frame(timeline_frame, "STRATEGY A: USE FIRST (BLOCK B/C)", "#4682B4")
        self.frame_a.pack(fill="x", pady=10)

        tk.Frame(timeline_frame, bg="#555", height=2).pack(fill="x", pady=20)

        self.frame_b = self.create_strategy_frame(timeline_frame, "STRATEGY B: SMART HOLD", "#E9967A")
        self.frame_b.pack(fill="x", pady=10)

        # Right Side: Stats & Graph
        right_panel = tk.Frame(main_container, bg="#252525", width=350)
        right_panel.pack(side="right", fill="y")
        
        # Stats Area
        tk.Label(right_panel, text="CARD DISTRIBUTION", bg="#252525", fg="white", font=("Arial", 12, "bold")).pack(pady=(10, 5))
        
        columns = ("card", "a", "b", "delta")
        self.tree = ttk.Treeview(right_panel, columns=columns, show="headings", height=20)
        self.tree.heading("card", text="Card")
        self.tree.heading("a", text="A")
        self.tree.heading("b", text="B")
        self.tree.heading("delta", text="Δ")
        
        self.tree.column("card", width=90)
        self.tree.column("a", width=40, anchor="center")
        self.tree.column("b", width=40, anchor="center")
        self.tree.column("delta", width=50, anchor="center")
        
        self.tree.pack(fill="x", padx=10, pady=5)
        
        # Graph Area
        tk.Label(right_panel, text="VALUE OVER TIME", bg="#252525", fg="white", font=("Arial", 12, "bold")).pack(pady=(20, 5))
        
        self.graph_canvas = tk.Canvas(right_panel, bg="#222", height=250, highlightthickness=0)
        self.graph_canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def create_strategy_frame(self, parent, title, color):
        frame = tk.Frame(parent, bg="#252525", bd=2, relief="flat")
        
        header = tk.Frame(frame, bg=color, height=30)
        header.pack(fill="x")
        tk.Label(header, text=title, bg=color, fg="black", font=("Arial", 12, "bold")).pack(side="left", padx=10)
        
        lbl_val = tk.Label(header, text="Value: $0.00", bg=color, fg="black", font=("Consolas", 12, "bold"))
        lbl_val.pack(side="right", padx=10)
        
        lbl_depth = tk.Label(header, text="Queue Depth: 0", bg=color, fg="#333", font=("Arial", 10, "bold"))
        lbl_depth.pack(side="right", padx=20)
        
        lbl_desc = tk.Label(header, text="", bg=color, fg="#333", font=("Arial", 10, "italic"))
        lbl_desc.pack(side="left", padx=20)
        
        zones = tk.Frame(frame, bg="#252525", pady=10)
        zones.pack(fill="x")
        
        f_hand = tk.Frame(zones, bg="#252525")
        f_hand.pack(fill="x", pady=5)
        tk.Label(f_hand, text="HAND:", bg="#252525", fg="#AAA", width=15, anchor="e").pack(side="left")
        c_hand = tk.Frame(f_hand, bg="#252525")
        c_hand.pack(side="left")

        f_pack = tk.Frame(zones, bg="#252525")
        f_pack.pack(fill="x", pady=5)
        tk.Label(f_pack, text="PACK:", bg="#252525", fg="#AAA", width=15, anchor="e").pack(side="left")
        c_pack = tk.Frame(f_pack, bg="#252525")
        c_pack.pack(side="left")

        f_queue = tk.Frame(zones, bg="#252525")
        f_queue.pack(fill="x", pady=5)
        tk.Label(f_queue, text="NEXT IN QUEUE:", bg="#252525", fg="#AAA", width=15, anchor="e").pack(side="left")
        c_queue = tk.Frame(f_queue, bg="#252525")
        c_queue.pack(side="left")
        
        frame.lbl_val = lbl_val
        frame.lbl_depth = lbl_depth
        frame.lbl_desc = lbl_desc
        frame.c_hand = c_hand
        frame.c_pack = c_pack
        frame.c_queue = c_queue
        
        return frame

    def draw_card(self, parent, name, status="normal"):
        color = CARD_MAP.get(name, {}).get("color", "#FF4500") 
        val = CARD_MAP.get(name, {}).get("val", 9.6)
        
        bg = color
        fg = "black"
        text = f"{name}\n${val}"
        bd = 1
        relief = "raised"

        if status == "burned":
            bg = "#333"
            fg = "#666"
            text = f"{name}\n(BURNED)"
            relief = "flat"
        elif status == "blocked":
            bg = "#444"
            fg = "#AAA"
            text = f"{name}\n(BLOCKED)"
            relief = "sunken"
        elif status == "picked":
            bd = 3
            text = f"{name}\n(+${val})"

        lbl = tk.Label(parent, text=text, bg=bg, fg=fg, width=10, height=3, relief=relief, bd=bd, font=("Arial", 8))
        lbl.pack(side="left", padx=2)

    def generate_seed(self):
        full_pool = POOL + ["Emperor"]
        self.seed_queue = [random.choice(full_pool) for _ in range(2000)]
        self.precompute_timelines()
        self.step_index = 0
        self.update_display()

    def get_card_val(self, name):
        if name == "Emperor": return EMPEROR_EV
        return CARD_MAP.get(name, {'val': 0})['val']

    def can_use_before_pack(self, card, last_used):
        if card in INSTANT_USE_CARDS: return True
        if card == "Fool":
            if last_used in ["Hermit", "Temperance", "Death"]: return True
        return False

    def precompute_timelines(self):
        self.history_a = []
        self.history_b = []
        
        val_a = 0
        val_b = 0
        idx_a = 0
        idx_b = 0
        counts_a = Counter()
        counts_b = Counter()
        
        last_used_a = None 

        for i in range(self.cycle_count):
            steps_a, val_a, idx_a, counts_a, last_used_a = self.run_cycle_a(i+1, val_a, idx_a, counts_a, last_used_a)
            steps_b, val_b, idx_b, counts_b = self.run_cycle_b(i+1, val_b, idx_b, counts_b)
            
            max_len = max(len(steps_a), len(steps_b))
            while len(steps_a) < max_len:
                last = steps_a[-1].copy()
                last['desc'] = "Waiting for Strategy B..."
                steps_a.append(last)
            while len(steps_b) < max_len:
                last = steps_b[-1].copy()
                last['desc'] = "Waiting for Strategy A..."
                steps_b.append(last)
                
            self.history_a.extend(steps_a)
            self.history_b.extend(steps_b)

    def run_cycle_a(self, cycle_num, val, idx, counts, last_used):
        steps = []
        hand = ["Emperor"]
        pack = []
        
        def get_next():
            nonlocal idx
            c = self.seed_queue[idx]
            idx += 1
            return c
            
        steps.append({"idx": idx, "h": list(hand), "p": [], "v": val, "c": counts.copy(), "desc": f"Cycle {cycle_num} Start"})
        
        # 1. Use Emperor
        hand = [] 
        emp_cards = []
        burned = []
        
        while len(emp_cards) < 1:
            c = get_next()
            if c == "Emperor": burned.append(c)
            else: emp_cards.append(c)
        
        while len(emp_cards) < 2:
            c = get_next()
            if c == "Emperor": burned.append(c)
            elif c in emp_cards: burned.append(c)
            else: emp_cards.append(c)
            
        hand = list(emp_cards)
        counts.update(emp_cards)
        
        steps.append({"idx": idx, "h": list(hand), "p": [], "v": val, "c": counts.copy(), "desc": "Used Emperor", "burned": burned})
        
        # 2. Manage Hand (Use S-Tier, Block B/C Tier)
        temp_hand = list(hand)
        hand = []
        used_cards = []
        
        for c in temp_hand:
            if self.can_use_before_pack(c, last_used):
                val += self.get_card_val(c)
                last_used = c 
                used_cards.append(c)
                steps.append({"idx": idx, "h": list(hand) + [c for c in temp_hand if c not in used_cards and c not in hand], "p": [], "v": val, "c": counts.copy(), "desc": f"Used {c}"})
            else:
                hand.append(c)
        
        # If hand full (2), discard worst
        if len(hand) > 1:
            hand.sort(key=lambda x: self.get_card_val(x))
            discarded = hand.pop(0) 
            steps.append({"idx": idx, "h": list(hand), "p": [], "v": val, "c": counts.copy(), "desc": f"Hand full. Discarded {discarded}."})
            
        blocker_desc = f"Holding {hand[0]} to block" if hand else "Hand empty"
        steps.append({"idx": idx, "h": list(hand), "p": [], "v": val, "c": counts.copy(), "desc": blocker_desc})
        
        # 3. Open Pack
        pack = []
        burned = []
        while len(pack) < self.pack_size:
            c = get_next()
            if c in hand: burned.append(c)
            elif c in pack: burned.append(c)
            else: pack.append(c)
            
        steps.append({"idx": idx, "h": list(hand), "p": list(pack), "v": val, "c": counts.copy(), "desc": "Opened Pack", "burned": burned})
        
        # 4. Pick Best
        best_pack = max(pack, key=lambda x: self.get_card_val(x))
        
        if best_pack == "Emperor":
            emp_loot = []
            emp_burned = []
            while len(emp_loot) < 1:
                c = get_next()
                if c == "Emperor": emp_burned.append(c)
                else: emp_loot.append(c)
            while len(emp_loot) < 2:
                c = get_next()
                if c == "Emperor": emp_burned.append(c)
                elif c in emp_loot: emp_burned.append(c)
                else: emp_loot.append(c)
            
            loot_val = sum(self.get_card_val(c) for c in emp_loot)
            val += loot_val
            counts.update(emp_loot)
            
            if len(hand) > 0: hand = [] 
            hand = list(emp_loot)
            
            steps.append({"idx": idx, "h": list(hand), "p": list(pack), "v": val, "c": counts.copy(), "desc": f"Picked Emperor -> Got {emp_loot[0]}, {emp_loot[1]}", "burned": emp_burned})
            
        else:
            val += self.get_card_val(best_pack)
            counts[best_pack] += 1
            
            if len(hand) < 2:
                hand.append(best_pack)
            else:
                hand.pop(0)
                hand.append(best_pack)
                
            steps.append({"idx": idx, "h": list(hand), "p": list(pack), "v": val, "c": counts.copy(), "desc": f"Picked {best_pack}. Cycle Done."})
        
        hand = []
        
        return steps, val, idx, counts, last_used

    def run_cycle_b(self, cycle_num, val, idx, counts):
        steps = []
        hand = ["Emperor"]
        pack = []
        
        def get_next():
            nonlocal idx
            c = self.seed_queue[idx]
            idx += 1
            return c
        
        steps.append({"idx": idx, "h": list(hand), "p": [], "v": val, "c": counts.copy(), "desc": f"Cycle {cycle_num} Start"})
        
        # 1. Open Pack (Block Emperor)
        pack = []
        burned = []
        while len(pack) < self.pack_size:
            c = get_next()
            if c == "Emperor": burned.append(c)
            elif c in pack: burned.append(c)
            else: pack.append(c)
            
        steps.append({"idx": idx, "h": list(hand), "p": list(pack), "v": val, "c": counts.copy(), "desc": "Opened Pack (Emperor Blocked)", "burned": burned})
        
        # 2. Decision
        s_tiers = [c for c in pack if self.get_card_val(c) >= 10]
        
        if s_tiers:
            best_pack = max(pack, key=lambda x: self.get_card_val(x))
            val += self.get_card_val(best_pack)
            counts[best_pack] += 1
            
            steps.append({"idx": idx, "h": ["Emperor"], "p": [], "v": val, "c": counts.copy(), "desc": f"Found S-Tier! Picked {best_pack}."})
            
            emp_cards = []
            burned = []
            while len(emp_cards) < 1:
                c = get_next()
                if c == "Emperor": burned.append(c)
                else: emp_cards.append(c)
            while len(emp_cards) < 2:
                c = get_next()
                if c == "Emperor": burned.append(c)
                elif c in emp_cards: burned.append(c)
                else: emp_cards.append(c)
            
            val += sum(self.get_card_val(c) for c in emp_cards)
            counts.update(emp_cards)
            steps.append({"idx": idx, "h": list(emp_cards), "p": [], "v": val, "c": counts.copy(), "desc": "Used Emperor (No Filter)", "burned": burned})
            
        else:
            emp_cards = []
            burned = []
            while len(emp_cards) < 1:
                c = get_next()
                if c == "Emperor": burned.append(c)
                elif c in pack: burned.append(c)
                else: emp_cards.append(c)
            while len(emp_cards) < 2:
                c = get_next()
                if c == "Emperor": burned.append(c)
                elif c in pack: burned.append(c)
                elif c in emp_cards: burned.append(c)
                else: emp_cards.append(c)
            
            val += sum(self.get_card_val(c) for c in emp_cards)
            counts.update(emp_cards)
            steps.append({"idx": idx, "h": list(emp_cards), "p": list(pack), "v": val, "c": counts.copy(), "desc": "Used Emperor (Filtered)", "burned": burned})
            
            best_pack = max(pack, key=lambda x: self.get_card_val(x))
            val += self.get_card_val(best_pack)
            counts[best_pack] += 1
            steps.append({"idx": idx, "h": [], "p": [], "v": val, "c": counts.copy(), "desc": f"Picked {best_pack}. Cycle Done."})
            
        return steps, val, idx, counts

    def update_display(self):
        max_step = max(len(self.history_a), len(self.history_b)) - 1
        self.step_index = max(0, min(self.step_index, max_step))
        
        self.lbl_step.config(text=f"Step {self.step_index + 1}")
        
        state_a = self.history_a[self.step_index] if self.step_index < len(self.history_a) else self.history_a[-1]
        state_b = self.history_b[self.step_index] if self.step_index < len(self.history_b) else self.history_b[-1]
        
        self.render_frame(self.frame_a, state_a)
        self.render_frame(self.frame_b, state_b)
        self.update_stats(state_a['c'], state_b['c'])
        self.draw_graph()

    def render_frame(self, frame, state):
        for w in frame.c_hand.winfo_children(): w.destroy()
        for w in frame.c_pack.winfo_children(): w.destroy()
        for w in frame.c_queue.winfo_children(): w.destroy()
        
        frame.lbl_val.config(text=f"Value: ${state['v']:.2f}")
        frame.lbl_depth.config(text=f"Queue Depth: {state['idx']}")
        frame.lbl_desc.config(text=state['desc'])
        
        for c in state['h']:
            self.draw_card(frame.c_hand, c, "picked")
        for c in state['p']:
            self.draw_card(frame.c_pack, c)
        if 'burned' in state:
            for c in state['burned']:
                self.draw_card(frame.c_queue, c, "burned")
        
        current_idx = state['idx']
        for c in self.seed_queue[current_idx : current_idx + 10]:
            self.draw_card(frame.c_queue, c, "normal")

    def update_stats(self, counts_a, counts_b):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        all_cards = set(counts_a.keys()) | set(counts_b.keys())
        
        def sort_key(c):
            if c == "Emperor": return (100, 100)
            return (CARD_MAP[c]['val'], c)
            
        sorted_cards = sorted(list(all_cards), key=sort_key, reverse=True)
        
        for card in sorted_cards:
            ca = counts_a.get(card, 0)
            cb = counts_b.get(card, 0)
            delta = cb - ca
            
            tag = "neutral"
            if delta > 0: tag = "pos"
            elif delta < 0: tag = "neg"
            
            self.tree.insert("", "end", values=(card, ca, cb, f"{delta:+}"), tags=(tag,))
            
        self.tree.tag_configure("pos", foreground="#90EE90")
        self.tree.tag_configure("neg", foreground="#FF6347")
        self.tree.tag_configure("neutral", foreground="white")

    def draw_graph(self):
        self.graph_canvas.delete("all")
        
        w = self.graph_canvas.winfo_width()
        h = self.graph_canvas.winfo_height()
        if w < 10: return 
        
        vals_a = [s['v'] for s in self.history_a]
        vals_b = [s['v'] for s in self.history_b]
        
        max_len = max(len(vals_a), len(vals_b))
        max_val = max(max(vals_a), max(vals_b))
        if max_val == 0: max_val = 1
        
        pad_x = 20
        pad_y = 20
        graph_w = w - 2 * pad_x
        graph_h = h - 2 * pad_y
        
        x_scale = graph_w / max(1, max_len - 1)
        y_scale = graph_h / max_val
        
        def plot_line(data, color):
            points = []
            for i, val in enumerate(data):
                x = pad_x + i * x_scale
                y = h - pad_y - (val * y_scale)
                points.append(x)
                points.append(y)
            if len(points) >= 4:
                self.graph_canvas.create_line(points, fill=color, width=2)

        plot_line(vals_a, "#4682B4")
        plot_line(vals_b, "#E9967A")
        
        curr_x = pad_x + self.step_index * x_scale
        self.graph_canvas.create_line(curr_x, pad_y, curr_x, h - pad_y, fill="white", dash=(4, 4))

    def next_step(self):
        self.step_index += 1
        self.update_display()

    def prev_step(self):
        self.step_index -= 1
        self.update_display()
        
    def jump_step(self):
        self.step_index += 50
        self.update_display()

if __name__ == "__main__":
    root = tk.Tk()
    app = TimelineApp(root)
    root.mainloop()