"""Turn menu-source.json (raw PDF text) into a clean menu.json keyed by date."""
import json, re
from datetime import datetime

MONTHS = ["january","february","march","april","may","june","july",
          "august","september","october","november","december"]

# Lines ending in these words are the first half of a wrapped item.
GLUE_END = {"or","and","with","all","a","the","of","&","spicy","veggie"}

def clean(s):
    s = re.sub(r"[^\x20-\x7E]", " ", s)          # drop stray icon characters
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([,.)])", r"\1", s)          # "Cheese , Beef" -> "Cheese, Beef"
    s = re.sub(r"\(\s+", "(", s)
    return s

def group_items(lines, kind):
    """Merge wrapped PDF lines back into whole menu items."""
    items = []
    for raw in lines:
        if not raw.strip():
            continue
        text = clean(raw)
        if not text:
            continue
        if text.lower() == "monthly featured entree":
            continue
        starts_cont = (raw[:1].isspace() or text[0] in ",(" or text[0].islower()
                       or len(text.split()) == 1
                       or (text.lower().endswith("pizza") and items
                           and items[-1].lower().endswith("pepperoni")))
        prev_glue = bool(items) and items[-1].split()[-1].lower().strip(",") in GLUE_END
        # "Variety of ..." always begins a new item
        if items and not text.lower().startswith("variety") and (starts_cont or prev_glue):
            items[-1] = clean(items[-1] + " " + text)
        else:
            items.append(text)
    if kind == "breakfast":
        # one entree per day; drop the daily cereal / bar boilerplate
        items = [i for i in items if not i.lower().startswith("variety of")]
        items = [clean(" ".join(items))] if items else []
    # a mid-line "or" fragment like "Cheese , Beef Pepperoni, or Veggie Pizza" stays whole
    return items

def parse_month(text, label, year):
    month = next(i + 1 for i, m in enumerate(MONTHS) if m in label.lower())
    lines = text.split("\n")
    days, current = {}, None
    for line in lines:
        s = line.strip()
        if s.startswith("Meal Prices"):
            break
        m = re.match(r"^(\d{1,2})(?:\s+(.*))?$", s)
        if m and 1 <= int(m.group(1)) <= 31:
            current = int(m.group(1))
            days[current] = []
            if m.group(2):
                days[current].append(m.group(2))     # "10 Monthly Featured Entree"
        elif current is not None:
            days[current].append(line)
    out = {}
    for d, ls in days.items():
        out[f"{year:04d}-{month:02d}-{d:02d}"] = ls
    return out

def main():
    src = json.load(open("menu-source.json", encoding="utf-8"))
    year = datetime.fromisoformat(src["updated"]).year
    result = {"updated": src["updated"], "days": {}}
    for kind, info in src["menus"].items():
        parsed = parse_month(info["text"], info["label"], year)
        for date, ls in parsed.items():
            day = result["days"].setdefault(date, {"breakfast": [], "lunch": []})
            if any("no school" in l.lower() for l in ls):
                day[kind] = ["No school"]
            else:
                day[kind] = group_items(ls, kind)
    json.dump(result, open("menu.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"Wrote menu.json with {len(result['days'])} days")

if __name__ == "__main__":
    main()
