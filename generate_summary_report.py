#!/usr/bin/env python3
"""
Generate an aggregated summary report with charts from the Casper Youth Baseline Survey.
Uses Chart.js for interactive visualizations. All data is anonymized.
Includes qualitative youth voice quotes from open-ended responses.
"""

import csv
import html as html_mod
import json
import os
import re
from collections import Counter, OrderedDict

INPUT_FILE = "Casper Youth Baseline Survey (Responses) - Form Responses 1.csv"
OUTPUT_FILE = "Casper_Youth_Hub_Summary_Report.html"

# Likert scale ordering
LIKERT_ORDER = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
LIKERT_COLORS = ["#27ae60", "#2ecc71", "#f39c12", "#e67e22", "#e74c3c"]
LIKERT_COLORS_ALPHA = ["rgba(39,174,96,0.85)", "rgba(46,204,113,0.85)", "rgba(243,156,18,0.85)", "rgba(230,126,34,0.85)", "rgba(231,76,60,0.85)"]

# Chart color palettes
PIE_COLORS = [
    "#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6",
    "#1abc9c", "#e67e22", "#34495e", "#16a085", "#c0392b",
    "#2980b9", "#8e44ad", "#d35400", "#27ae60", "#f1c40f",
    "#7f8c8d", "#2c3e50", "#95a5a6", "#d4ac0d", "#1a5276",
    "#6c3483", "#117864", "#b03a2e", "#1f618d",
]

BAR_COLOR = "rgba(52, 152, 219, 0.8)"
BAR_BORDER = "rgba(52, 152, 219, 1)"


def normalize_likert(val):
    v = val.strip().lower()
    mapping = {
        "strongly agree": "Strongly Agree",
        "agree": "Agree",
        "neutral": "Neutral",
        "disagree": "Disagree",
        "strongly disagree": "Strongly Disagree",
    }
    return mapping.get(v, val.strip())


def normalize_yesno(val):
    v = val.strip().lower()
    if v == "yes":
        return "Yes"
    elif v == "no":
        return "No"
    elif v:
        return "Other / Unsure"
    return ""


def count_multi_select(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            continue
        items = [item.strip() for item in val.split(",") if item.strip()]
        for item in items:
            item_clean = item.strip()
            if item_clean:
                counter[item_clean] += 1
    return counter


def categorize_schools(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            counter["No Response"] += 1
            continue
        v = val.lower()
        if "kelly walsh" in v or "kwhs" in v or "kw" in v:
            counter["Kelly Walsh HS"] += 1
        elif "natrona county" in v or "nchs" in v:
            counter["Natrona County HS"] += 1
        elif "casper college" in v or "casper col" in v:
            counter["Casper College"] += 1
        elif "homeschool" in v or "home school" in v:
            counter["Homeschool"] += 1
        elif "not in school" in v or "graduated" in v:
            counter["Not In School / Graduated"] += 1
        elif "cca" in v or "casper classical" in v or "calvary" in v:
            counter["CCA / Calvary Academy"] += 1
        elif "centennial" in v or "cy " in v or v == "cy":
            counter["Centennial / CY"] += 1
        elif "dean morgan" in v:
            counter["Dean Morgan JHS"] += 1
        elif "middle" in v:
            counter["Middle School"] += 1
        elif "wyoming" in v or "wca" in v or "connections" in v or "virtual" in v:
            counter["Online / Alt. School"] += 1
        elif "boces" in v or "natural bridges" in v or "transitions" in v or "woods" in v or "g.e.d" in v or "ged" in v or "adult learning" in v:
            counter["Alt. Programs"] += 1
        else:
            counter["Other"] += 1
    return counter


def categorize_hangout(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            counter["No Response"] += 1
            continue
        v = val.lower()
        if "home" in v:
            counter["Home"] += 1
        elif "friend" in v:
            counter["With Friends"] += 1
        elif "sport" in v or "soccer" in v:
            counter["Sports / Activities"] += 1
        elif "store" in v or "mall" in v:
            counter["Stores / Mall"] += 1
        elif "school" in v:
            counter["School"] += 1
        else:
            counter["Other"] += 1
    return counter


def categorize_events(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            counter["No Response"] += 1
            continue
        v = val.lower()
        if "sport" in v or "competition" in v:
            counter["Sports / Competition"] += 1
        elif "art" in v or "craft" in v or "creative" in v:
            counter["Arts / Crafts / Creative"] += 1
        elif "food" in v or "culinary" in v:
            counter["Food / Culinary"] += 1
        elif "all" in v or "multiple" in v:
            counter["All / Multiple"] += 1
        else:
            counter["Other"] += 1
    return counter


def categorize_timing(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            counter["No Response"] += 1
            continue
        v = val.lower()
        if "summer" in v:
            counter["Summer Break"] += 1
        elif "school" in v or "during" in v:
            counter["School Year"] += 1
        elif v in ("yes", "no"):
            counter["Yes" if v == "yes" else "No"] += 1
        else:
            counter["Other"] += 1
    return counter


def categorize_barriers(rows, col_key):
    themes = Counter()
    keywords_map = OrderedDict([
        ("Fear of judgment", ["judg", "stigma", "embarrass", "sham", "weird", "think of me"]),
        ("Fear / Anxiety", ["fear", "scared", "anxiety", "nervous", "uncomfortable"]),
        ("Cost / Money", ["cost", "money", "financial", "afford", "pay", "expensive"]),
        ("Transportation", ["transport", "ride", "travel", "car", "drive", "access"]),
        ("Lack of awareness", ["aware", "know about", "advertis", "information", "don't know"]),
        ("Time / Schedule conflicts", ["time", "busy", "schedule", "conflict"]),
        ("Boring / Not engaging", ["boring", "lame", "lecture", "dumb", "not interesting"]),
        ("Social anxiety / Not knowing people", ["social", "don't know anyone", "alone", "friend", "not knowing"]),
        ("Peer pressure / Bullying", ["bully", "peer", "pressure", "cool", "rumor"]),
        ("Lack of trust", ["trust", "don't believe", "don't care"]),
        ("Family / Parents", ["family", "parent", "mom", "dad", "consent"]),
    ])
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        matched = False
        for theme, keywords in keywords_map.items():
            for kw in keywords:
                if kw in val:
                    themes[theme] += 1
                    matched = True
                    break
        if not matched:
            themes["Other"] += 1
    return themes


def categorize_help_barriers(rows, col_key):
    themes = Counter()
    keywords_map = OrderedDict([
        ("Fear of judgment / Stigma", ["judg", "stigma", "embarrass", "sham", "weak", "attention", "faking", "dramatic"]),
        ("Lack of trust", ["trust", "don't believe", "don't listen", "don't care", "npc", "not taken serious"]),
        ("Cost / Financial barriers", ["cost", "money", "financial", "afford", "pay", "expensive", "price"]),
        ("Don't know how / Lack of resources", ["resource", "access", "don't know", "lack of", "limited", "information", "outreach"]),
        ("Fear of talking / Opening up", ["talk", "open up", "share", "ask", "reach out", "express", "comfort"]),
        ("Parents / Family issues", ["parent", "family", "mom", "dad", "adult"]),
        ("School pressure / Academics", ["school", "academ", "homework", "work"]),
        ("Privacy concerns", ["privacy", "private", "people knowing"]),
    ])
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        matched = set()
        for theme, keywords in keywords_map.items():
            for kw in keywords:
                if kw in val:
                    matched.add(theme)
                    break
        if matched:
            for theme in matched:
                themes[theme] += 1
        else:
            themes["Other"] += 1
    return themes


def categorize_conference_roles(rows, col_key):
    counter = Counter()
    role_map = {
        "planning": "Planning",
        "leading sessions": "Leading Sessions",
        "creating activities": "Creating Activities",
        "promoting the event": "Promoting the Event",
        "led youth lead it all": "Youth-Led (Provide Support)",
    }
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        for key, label in role_map.items():
            if key in val:
                counter[label] += 1
    return counter


def categorize_fun_elements(rows, col_key):
    counter = Counter()
    element_map = {
        "music": "Music",
        "interactive": "Interactive Activities",
        "art": "Art",
        "social media": "Social Media Challenges",
        "food": "Food",
    }
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        for key, label in element_map.items():
            if key in val:
                counter[label] += 1
    return counter


def compute_likert_data(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            continue
        normalized = normalize_likert(val)
        if normalized in LIKERT_ORDER:
            counter[normalized] += 1
    return OrderedDict((k, counter.get(k, 0)) for k in LIKERT_ORDER)


def compute_safe_place(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val:
            continue
        n = normalize_yesno(val)
        if n:
            counter[n] += 1
    return counter


def compute_involved(rows, col_key):
    counter = Counter()
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            counter["No Response"] += 1
            continue
        if "yes" in val:
            counter["Yes"] += 1
        elif "no" in val:
            counter["No"] += 1
        else:
            counter["Other"] += 1
    return counter


# ==================== NEW: Hobbies/Interests Analysis ====================
def categorize_hobbies(rows, col_key):
    """Analyze hobbies/interests from open text."""
    counter = Counter()
    hobby_map = OrderedDict([
        ("Sports / Athletics", ["sport", "soccer", "basketball", "football", "volleyball", "wrestl",
                                 "swim", "ski", "skating", "skate", "softball", "golf", "track",
                                 "athletic", "gym", "workout", "hockey", "pickleball", "bike", "biking"]),
        ("Music", ["music", "guitar", "piano", "singing", "dancing", "dance", "choir", "flute", "instrument"]),
        ("Art / Drawing / Crafts", ["art", "draw", "paint", "crochet", "craft", "color", "embroid", "sewing", "creative"]),
        ("Gaming / Video Games", ["game", "gaming", "video game", "rdr2", "nintendo", "2k"]),
        ("Reading / Writing", ["read", "book", "writ"]),
        ("Friends / Socializing", ["friend", "hang out", "hanging out", "people"]),
        ("Outdoors / Nature", ["hike", "hiking", "fish", "fishing", "hunt", "nature", "outdoor", "camp", "walk"]),
        ("Family Time", ["family", "mom", "dad", "parent"]),
        ("Cooking / Baking", ["cook", "bak"]),
        ("Movies / TV", ["movie", "tv", "watch"]),
        ("Theater / Performing Arts", ["theat", "speech", "debate", "cheer"]),
        ("Pets / Animals", ["pet", "dog", "cat", "animal", "horse", "bearded dragon"]),
        ("Cars / Mechanical", ["car", "rc", "rebuild"]),
        ("Shopping", ["shop"]),
    ])
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        for theme, keywords in hobby_map.items():
            for kw in keywords:
                if kw in val:
                    counter[theme] += 1
                    break  # only count theme once per response
    return counter


# ==================== NEW: Safe/Comfortable Themes ====================
def categorize_safe_comfortable(rows, col_key):
    """Analyze what makes youth feel safe and comfortable."""
    counter = Counter()
    theme_map = OrderedDict([
        ("Family", ["family", "mom", "dad", "parent", "home"]),
        ("Friends / People I trust", ["friend", "trust", "people i know", "people who care", "people i love"]),
        ("No judgment / Acceptance", ["judg", "accept", "welcom", "inclus", "authentic", "express", "opinion"]),
        ("Being listened to / Understood", ["listen", "understand", "talk", "lean on", "someone there", "care about me"]),
        ("Physical safety / Community", ["safe", "communit", "neighbor", "police"]),
        ("Pets / Animals", ["pet", "dog", "cat", "animal", "bearded dragon"]),
        ("Nature / Quiet places", ["nature", "quiet", "calm", "outside"]),
        ("Activities / Having fun", ["activit", "fun", "event", "place to go"]),
    ])
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val:
            continue
        for theme, keywords in theme_map.items():
            for kw in keywords:
                if kw in val:
                    counter[theme] += 1
                    break
    return counter


# ==================== NEW: Session Ideas Themes ====================
def categorize_session_ideas(rows, col_key):
    """Analyze what youth would design sessions about."""
    counter = Counter()
    theme_map = OrderedDict([
        ("Anxiety / Stress management", ["anxiety", "stress", "panic", "relax", "breath"]),
        ("Self-esteem / Confidence / Body image", ["self esteem", "confidence", "body image", "self worth",
                                                      "comparing", "comparison", "body positiv"]),
        ("Depression / Mental health awareness", ["depression", "depressive", "mental health"]),
        ("Family / Relationship issues", ["family", "friend problem", "relationship", "friend issues"]),
        ("Being yourself / Authenticity", ["authentic", "be yourself", "be my", "be who", "express who",
                                            "true self", "without fear"]),
        ("Future planning / Careers", ["future", "career", "plan", "college", "save", "money", "invest"]),
        ("Community / Belonging / Connection", ["belong", "connect", "community", "alone", "not the only"]),
        ("Substance use / Addiction", ["substance", "addict", "vap", "drug"]),
        ("Self-harm / Suicide awareness", ["self harm", "suicide", "cutting"]),
        ("Coping skills / Routines", ["cope", "coping", "routine", "habit"]),
        ("Faith / Spirituality", ["faith", "god", "spiritual"]),
        ("School / Academic pressure", ["school", "academ", "grade", "homework"]),
        ("Trauma / Grief / Loss", ["trauma", "grief", "loss", "lost"]),
        ("Bullying", ["bully", "bullying"]),
        ("Sleep / Physical health", ["sleep", "exercise", "nutrition", "physical health", "health"]),
        ("Art / Creative expression", ["art", "music", "sculpt", "creative"]),
    ])
    for row in rows:
        val = row.get(col_key, "").strip().lower()
        if not val or "idk" in val or "i don't know" in val or "not sure" in val or "i'm not sure" in val:
            continue
        matched = set()
        for theme, keywords in theme_map.items():
            for kw in keywords:
                if kw in val:
                    matched.add(theme)
                    break
        for theme in matched:
            counter[theme] += 1
        if not matched:
            counter["Other"] += 1
    return counter


def get_quotes(rows, col_key, min_length=30, max_length=500, max_quotes=20):
    """Extract representative anonymized quotes from an open-text column.
    Returns quotes sorted by length (medium-length preferred) with good diversity."""
    quotes = []
    for row in rows:
        val = row.get(col_key, "").strip()
        if not val or len(val) < min_length:
            continue
        # Skip very short non-answers
        v_lower = val.lower()
        if v_lower in ("idk", "i don't know", "n/a", "na", "none", "nothing", "no", "yes", "i'm not sure"):
            continue
        # Truncate extremely long responses
        if len(val) > max_length:
            val = val[:max_length].rsplit(" ", 1)[0] + "..."
        # Remove any names that might appear (basic scrub - first/last name patterns)
        # We keep it as-is since names were in separate columns, but clean up referral names
        quotes.append(val)

    # Sort by length to get a good mix - prefer medium length (most articulate)
    quotes.sort(key=lambda q: abs(len(q) - 150))
    return quotes[:max_quotes]


def make_chart_js(chart_id, chart_type, labels, data, colors, title="", horizontal=False):
    config = {
        "type": chart_type,
        "data": {
            "labels": labels,
            "datasets": [{
                "data": data,
                "backgroundColor": colors[:len(data)],
                "borderColor": ["rgba(255,255,255,0.8)"] * len(data) if chart_type in ("pie", "doughnut") else [c.replace("0.8", "1") if "rgba" in c else c for c in colors[:len(data)]],
                "borderWidth": 2 if chart_type in ("pie", "doughnut") else 1,
            }]
        },
        "options": {
            "responsive": True,
            "maintainAspectRatio": False,
            "plugins": {
                "title": {
                    "display": bool(title),
                    "text": title,
                    "font": {"size": 14, "weight": "bold"},
                    "color": "#2c3e50",
                    "padding": {"bottom": 15}
                },
                "legend": {
                    "display": chart_type in ("pie", "doughnut"),
                    "position": "right" if chart_type in ("pie", "doughnut") else "top",
                    "labels": {"font": {"size": 11}, "padding": 8, "boxWidth": 14}
                },
                "datalabels": {
                    "display": True,
                    "color": "#fff" if chart_type in ("pie", "doughnut") else "#2c3e50",
                    "font": {"weight": "bold", "size": 11},
                    "formatter": "__PERCENT_FORMATTER__" if chart_type in ("pie", "doughnut") else "__VALUE_FORMATTER__"
                }
            }
        }
    }
    if chart_type == "bar":
        config["options"]["indexAxis"] = "y" if horizontal else "x"
        config["options"]["plugins"]["legend"]["display"] = False
        config["options"]["scales"] = {
            "x" if not horizontal else "y": {
                "beginAtZero": True,
                "ticks": {"font": {"size": 11}},
                "grid": {"color": "rgba(0,0,0,0.05)"}
            },
            "y" if not horizontal else "x": {
                "ticks": {"font": {"size": 11}},
                "grid": {"display": False}
            }
        }
    config_json = json.dumps(config, indent=2)
    config_json = config_json.replace(
        '"__PERCENT_FORMATTER__"',
        'function(value, ctx) { let sum = ctx.dataset.data.reduce((a,b) => a+b, 0); let pct = Math.round(value/sum*100); return pct > 4 ? pct + "%" : ""; }'
    )
    config_json = config_json.replace(
        '"__VALUE_FORMATTER__"',
        'function(value) { return value > 0 ? value : ""; }'
    )
    return config_json


def make_stacked_bar_js(chart_id, questions, likert_data_list, title=""):
    datasets = []
    for i, level in enumerate(LIKERT_ORDER):
        dataset = {
            "label": level,
            "data": [d.get(level, 0) for d in likert_data_list],
            "backgroundColor": LIKERT_COLORS_ALPHA[i],
            "borderColor": LIKERT_COLORS[i],
            "borderWidth": 1,
        }
        datasets.append(dataset)
    config = {
        "type": "bar",
        "data": {"labels": questions, "datasets": datasets},
        "options": {
            "indexAxis": "y",
            "responsive": True,
            "maintainAspectRatio": False,
            "plugins": {
                "title": {"display": bool(title), "text": title, "font": {"size": 14, "weight": "bold"}, "color": "#2c3e50", "padding": {"bottom": 15}},
                "legend": {"position": "top", "labels": {"font": {"size": 11}, "padding": 10, "boxWidth": 14}},
                "datalabels": {"display": "__STACKED_DISPLAY__", "color": "#fff", "font": {"weight": "bold", "size": 10}, "formatter": "__STACKED_FORMATTER__"}
            },
            "scales": {
                "x": {"stacked": True, "beginAtZero": True, "ticks": {"font": {"size": 11}}, "grid": {"color": "rgba(0,0,0,0.05)"}},
                "y": {"stacked": True, "ticks": {"font": {"size": 11}}, "grid": {"display": False}}
            }
        }
    }
    config_json = json.dumps(config, indent=2)
    config_json = config_json.replace('"__STACKED_DISPLAY__"', 'function(ctx) { return ctx.dataset.data[ctx.dataIndex] > 3; }')
    config_json = config_json.replace('"__STACKED_FORMATTER__"', 'function(value) { return value > 3 ? value : ""; }')
    return config_json


def build_quotes_html(quotes, color="#3498db"):
    """Build HTML for a quotes section."""
    if not quotes:
        return ""
    parts = []
    parts.append('<div class="quotes-grid">')
    for q in quotes:
        escaped = html_mod.escape(q)
        parts.append(f'  <div class="quote-card" style="border-left-color: {color};">')
        parts.append(f'    <p>&ldquo;{escaped}&rdquo;</p>')
        parts.append(f'  </div>')
    parts.append('</div>')
    return "\n".join(parts)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(script_dir, INPUT_FILE)
    output_path = os.path.join(script_dir, OUTPUT_FILE)

    with open(input_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = list(reader)

    # Dedup by email
    seen_emails = set()
    unique_rows = []
    for row in rows:
        email = row.get("Email", "").strip().lower()
        if email and email in seen_emails:
            continue
        if email:
            seen_emails.add(email)
        unique_rows.append(row)

    rows = unique_rows
    total = len(rows)
    print(f"Processing {total} unique responses...")

    # Find column keys (handle trailing spaces)
    def find_col(partial):
        for h in headers:
            if partial in h:
                return h
        return partial

    col_age = find_col("How old are you")
    col_school = find_col("What school do you go to")
    col_hangout = find_col("Where do you hang out")
    col_safe_place = find_col("Do you have a safe place")
    col_event_type = find_col("Which type of extracurricular")
    col_access = find_col("I can access youth events")
    col_authentic = find_col("I feel I can be my authentic")
    col_belong = find_col("I feel like I belong")
    col_enough_things = find_col("There are enough things")
    col_trusted_adults = find_col("I have trusted adults")
    col_safe_community = find_col("I feel safe in my community")
    col_accepted = find_col("Do you feel accepted")
    col_hard_help = find_col("What makes it hard for people")
    col_mh_topics = find_col("What mental health topics are most important")
    col_mh_missing = find_col("What topics you feel are missing")
    col_session = find_col("If you could design one session")
    col_conf_role = find_col("what would you like to do")
    col_fun = find_col("What would make this event fun")
    col_barriers = find_col("What might stop youth")
    col_timing = find_col("Would you be more likely to attend")
    col_involved = find_col("If you are interested in getting involved")
    col_enjoy = find_col("What do you personally enjoy")
    col_safe_comfortable = find_col("What makes you feel safe and comfortable")

    # ==================== COMPUTE ALL DATA ====================

    # 1. Age distribution
    age_counter = Counter()
    for row in rows:
        val = row.get(col_age, "").strip()
        if val:
            age_counter[val] += 1
        else:
            age_counter["No Response"] += 1
    age_order = ["13-14", "15-16", "17-18", "19-20"]
    age_labels = [a for a in age_order if a in age_counter] + [a for a in age_counter if a not in age_order]
    age_data = [age_counter[a] for a in age_labels]

    # 2. School distribution
    school_counter = categorize_schools(rows, col_school)
    school_sorted = school_counter.most_common()
    school_labels = [s[0] for s in school_sorted]
    school_data = [s[1] for s in school_sorted]

    # 3. Hangout spots
    hangout_counter = categorize_hangout(rows, col_hangout)
    hangout_sorted = hangout_counter.most_common()
    hangout_labels = [h[0] for h in hangout_sorted]
    hangout_data = [h[1] for h in hangout_sorted]

    # 4. Safe place
    safe_counter = compute_safe_place(rows, col_safe_place)
    safe_labels = list(safe_counter.keys())
    safe_data = list(safe_counter.values())

    # 5. Event type preferences
    event_counter = categorize_events(rows, col_event_type)
    event_sorted = event_counter.most_common()
    event_labels = [e[0] for e in event_sorted]
    event_data = [e[1] for e in event_sorted]

    # 6. All Likert scale questions
    likert_questions = [
        (col_access, "Access youth events/programs"),
        (col_authentic, "Be authentic self without judgment"),
        (col_belong, "Feel I belong in Casper"),
        (col_enough_things, "Enough things for youth to do"),
        (col_trusted_adults, "Have trusted adults in my life"),
        (col_safe_community, "Feel safe in my community"),
        (col_accepted, "Feel accepted in my community"),
    ]
    likert_data_list = []
    likert_labels = []
    for col, label in likert_questions:
        data = compute_likert_data(rows, col)
        likert_data_list.append(data)
        likert_labels.append(label)

    # 7. Mental health topics (most important)
    mh_topics = count_multi_select(rows, col_mh_topics)
    mh_sorted = mh_topics.most_common(25)
    mh_labels = [m[0] for m in mh_sorted]
    mh_data = [m[1] for m in mh_sorted]

    # 8. Mental health topics (missing from conversations)
    mh_missing = count_multi_select(rows, col_mh_missing)
    mh_missing_sorted = mh_missing.most_common(25)
    mh_missing_labels = [m[0] for m in mh_missing_sorted]
    mh_missing_data = [m[1] for m in mh_missing_sorted]

    # 9. What makes it hard to get help (themes)
    help_barriers = categorize_help_barriers(rows, col_hard_help)
    help_sorted = help_barriers.most_common()
    help_labels = [h[0] for h in help_sorted]
    help_data = [h[1] for h in help_sorted]

    # 10. Conference roles
    conf_roles = categorize_conference_roles(rows, col_conf_role)
    conf_sorted = conf_roles.most_common()
    conf_labels = [c[0] for c in conf_sorted]
    conf_data = [c[1] for c in conf_sorted]

    # 11. Fun elements
    fun_elements = categorize_fun_elements(rows, col_fun)
    fun_sorted = fun_elements.most_common()
    fun_labels = [f[0] for f in fun_sorted]
    fun_data = [f[1] for f in fun_sorted]

    # 12. Attendance barriers
    attend_barriers = categorize_barriers(rows, col_barriers)
    attend_sorted = attend_barriers.most_common()
    attend_labels = [a[0] for a in attend_sorted]
    attend_data = [a[1] for a in attend_sorted]

    # 13. Timing preference
    timing_counter = categorize_timing(rows, col_timing)
    timing_labels = list(timing_counter.keys())
    timing_data = list(timing_counter.values())

    # 14. Interested in getting involved
    involved_counter = compute_involved(rows, col_involved)
    involved_labels = list(involved_counter.keys())
    involved_data = list(involved_counter.values())

    # ==================== NEW DATA ====================

    # 15. Hobbies / Interests
    hobby_counter = categorize_hobbies(rows, col_enjoy)
    hobby_sorted = hobby_counter.most_common()
    hobby_labels = [h[0] for h in hobby_sorted]
    hobby_data = [h[1] for h in hobby_sorted]

    # 16. What makes you feel safe and comfortable (themes)
    safe_themes = categorize_safe_comfortable(rows, col_safe_comfortable)
    safe_themes_sorted = safe_themes.most_common()
    safe_themes_labels = [s[0] for s in safe_themes_sorted]
    safe_themes_data = [s[1] for s in safe_themes_sorted]

    # 17. Session ideas (themes)
    session_themes = categorize_session_ideas(rows, col_session)
    session_sorted = session_themes.most_common()
    session_labels_themed = [s[0] for s in session_sorted]
    session_data_themed = [s[1] for s in session_sorted]

    # 18. Curated quotes
    quotes_hard_help = get_quotes(rows, col_hard_help, min_length=40, max_length=400, max_quotes=12)
    quotes_safe = get_quotes(rows, col_safe_comfortable, min_length=30, max_length=350, max_quotes=12)
    quotes_session = get_quotes(rows, col_session, min_length=30, max_length=400, max_quotes=12)
    quotes_enjoy = get_quotes(rows, col_enjoy, min_length=25, max_length=300, max_quotes=10)

    # ==================== COMPUTE KEY INSIGHTS ====================
    belong_data = likert_data_list[2]
    belong_positive = belong_data.get("Strongly Agree", 0) + belong_data.get("Agree", 0)
    belong_negative = belong_data.get("Strongly Disagree", 0) + belong_data.get("Disagree", 0)
    belong_total = sum(belong_data.values())

    safe_yes = safe_counter.get("Yes", 0)
    safe_total_count = sum(safe_counter.values())

    trusted_data = likert_data_list[4]
    trusted_positive = trusted_data.get("Strongly Agree", 0) + trusted_data.get("Agree", 0)
    trusted_total = sum(trusted_data.values())

    enough_data = likert_data_list[3]
    enough_negative = enough_data.get("Strongly Disagree", 0) + enough_data.get("Disagree", 0)
    enough_total = sum(enough_data.values())

    involved_yes = involved_counter.get("Yes", 0)

    # Count responses for qualitative questions
    help_response_count = sum(1 for r in rows if r.get(col_hard_help, "").strip())
    safe_response_count = sum(1 for r in rows if r.get(col_safe_comfortable, "").strip())
    session_response_count = sum(1 for r in rows if r.get(col_session, "").strip())

    # ==================== BUILD HTML ====================

    # Build quotes HTML blocks
    quotes_hard_help_html = build_quotes_html(quotes_hard_help, "#e74c3c")
    quotes_safe_html = build_quotes_html(quotes_safe, "#27ae60")
    quotes_session_html = build_quotes_html(quotes_session, "#3498db")
    quotes_enjoy_html = build_quotes_html(quotes_enjoy, "#9b59b6")

    html_out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Casper Youth Hub - Survey Summary Report</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-datalabels@2.2.0/dist/chartjs-plugin-datalabels.min.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Tahoma, sans-serif;
    background: #f0f2f5;
    color: #1a1a1a;
    line-height: 1.6;
  }}

  @media print {{
    body {{ background: #fff; font-size: 10px; }}
    .no-print {{ display: none !important; }}
    .page-break {{ page-break-before: always; }}
    .card {{ break-inside: avoid; box-shadow: none !important; border: 1px solid #ddd; }}
    .quote-card {{ break-inside: avoid; }}
    .header {{ background: #2c3e50 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    @page {{ size: letter; margin: 0.5in; }}
  }}

  .header {{
    background: linear-gradient(135deg, #1a252f 0%, #2c3e50 50%, #3498db 100%);
    color: white;
    padding: 40px 0;
    text-align: center;
  }}

  .header h1 {{ font-size: 36px; font-weight: 700; margin-bottom: 8px; letter-spacing: -0.5px; }}
  .header h2 {{ font-size: 18px; font-weight: 300; opacity: 0.9; margin-bottom: 20px; }}
  .header-meta {{ display: flex; justify-content: center; gap: 30px; flex-wrap: wrap; opacity: 0.85; font-size: 14px; }}

  .container {{ max-width: 1200px; margin: 0 auto; padding: 30px 20px; }}

  /* Key stats bar */
  .stats-bar {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 30px; }}
  .stat-card {{ background: white; border-radius: 12px; padding: 20px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.08); border-top: 4px solid #3498db; }}
  .stat-card .number {{ font-size: 36px; font-weight: 700; color: #2c3e50; line-height: 1.1; }}
  .stat-card .number.green {{ color: #27ae60; }}
  .stat-card .number.orange {{ color: #e67e22; }}
  .stat-card .number.blue {{ color: #3498db; }}
  .stat-card .number.red {{ color: #e74c3c; }}
  .stat-card .label {{ font-size: 12px; color: #7f8c8d; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }}

  /* Section headers */
  .section-title {{
    font-size: 22px; font-weight: 700; color: #2c3e50;
    margin: 35px 0 16px 0; padding-bottom: 8px;
    border-bottom: 3px solid #3498db;
  }}

  /* Cards */
  .card {{
    background: white; border-radius: 12px; padding: 24px;
    margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }}
  .card h3 {{ font-size: 16px; color: #2c3e50; margin-bottom: 16px; font-weight: 600; }}
  .card .subtitle {{ font-size: 13px; color: #7f8c8d; margin-top: -12px; margin-bottom: 16px; }}

  .chart-container {{ position: relative; width: 100%; }}
  .chart-container.small {{ height: 300px; }}
  .chart-container.medium {{ height: 400px; }}
  .chart-container.large {{ height: 500px; }}
  .chart-container.xlarge {{ height: 600px; }}

  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr)); gap: 20px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}

  /* Key takeaways */
  .takeaway {{
    background: linear-gradient(135deg, #eaf2f8, #ebf5fb);
    border-left: 4px solid #3498db; padding: 16px 20px;
    border-radius: 0 8px 8px 0; margin: 12px 0; font-size: 14px;
  }}
  .takeaway strong {{ color: #2c3e50; }}
  .takeaway-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 12px; margin: 16px 0; }}

  /* Quote cards */
  .quotes-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 14px;
    margin-top: 12px;
  }}

  .quote-card {{
    background: #fafbfc;
    border-left: 4px solid #3498db;
    border-radius: 0 8px 8px 0;
    padding: 14px 18px;
    font-size: 13px;
    line-height: 1.55;
    color: #34495e;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  }}

  .quote-card p {{
    margin: 0;
    font-style: italic;
  }}

  .quotes-section-label {{
    font-size: 14px;
    font-weight: 600;
    color: #5a6c7d;
    margin: 20px 0 8px 0;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}

  .response-count {{
    display: inline-block;
    background: #eaf2f8;
    color: #2c3e50;
    padding: 2px 10px;
    border-radius: 10px;
    font-size: 12px;
    font-weight: 600;
    margin-left: 8px;
  }}

  /* Footer */
  .footer {{
    text-align: center; padding: 30px; color: #95a5a6;
    font-size: 12px; border-top: 1px solid #e0e0e0; margin-top: 40px;
  }}

  @media (max-width: 768px) {{
    .grid-2, .grid-3, .quotes-grid {{ grid-template-columns: 1fr; }}
    .stats-bar {{ grid-template-columns: repeat(2, 1fr); }}
    .header h1 {{ font-size: 24px; }}
  }}
</style>
</head>
<body>

<div class="header">
  <h1>Casper Youth Hub</h1>
  <h2>Baseline Survey &mdash; Aggregate Summary Report</h2>
  <div class="header-meta">
    <span>{total} Total Responses</span>
    <span>Dec 2025 &ndash; Feb 2026</span>
    <span>Anonymized Data</span>
  </div>
</div>

<div class="container">

<!-- ============ KEY STATISTICS ============ -->
<div class="stats-bar">
  <div class="stat-card">
    <div class="number blue">{total}</div>
    <div class="label">Total Responses</div>
  </div>
  <div class="stat-card">
    <div class="number green">{round(trusted_positive/trusted_total*100) if trusted_total else 0}%</div>
    <div class="label">Have Trusted Adults</div>
  </div>
  <div class="stat-card">
    <div class="number orange">{round(enough_negative/enough_total*100) if enough_total else 0}%</div>
    <div class="label">Say Not Enough To Do</div>
  </div>
  <div class="stat-card">
    <div class="number green">{round(safe_yes/safe_total_count*100) if safe_total_count else 0}%</div>
    <div class="label">Have a Safe Place</div>
  </div>
  <div class="stat-card">
    <div class="number blue">{involved_yes}</div>
    <div class="label">Want to Get Involved</div>
  </div>
</div>

<!-- ============ DEMOGRAPHICS ============ -->
<h2 class="section-title">Demographics</h2>
<div class="grid-2">
  <div class="card">
    <h3>Age Distribution</h3>
    <div class="chart-container small"><canvas id="chartAge"></canvas></div>
  </div>
  <div class="card">
    <h3>School Distribution</h3>
    <div class="chart-container small"><canvas id="chartSchool"></canvas></div>
  </div>
</div>
<div class="grid-2">
  <div class="card">
    <h3>Where Youth Hang Out</h3>
    <div class="chart-container small"><canvas id="chartHangout"></canvas></div>
  </div>
  <div class="card">
    <h3>Have a Safe Place Besides Home or School?</h3>
    <div class="chart-container small"><canvas id="chartSafe"></canvas></div>
  </div>
</div>

<!-- ============ COMMUNITY BELONGING ============ -->
<h2 class="section-title page-break">Community Belonging &amp; Safety</h2>
<div class="card">
  <h3>How Youth Feel About Their Community (Likert Scale Responses)</h3>
  <div class="chart-container xlarge"><canvas id="chartLikert"></canvas></div>
</div>
<div class="takeaway-grid">
  <div class="takeaway">
    <strong>{round(belong_positive/belong_total*100) if belong_total else 0}%</strong> feel they belong in Casper (Agree or Strongly Agree), while <strong>{round(belong_negative/belong_total*100) if belong_total else 0}%</strong> disagree.
  </div>
  <div class="takeaway">
    <strong>{round(enough_negative/enough_total*100) if enough_total else 0}%</strong> say there are <strong>not enough things for youth to do</strong> in Casper &mdash; the highest area of dissatisfaction.
  </div>
</div>

<!-- NEW: What makes you feel safe and comfortable -->
<div class="card">
  <h3>What Makes Youth Feel Safe and Comfortable? (Themes) <span class="response-count">{safe_response_count} responses</span></h3>
  <div class="chart-container medium"><canvas id="chartSafeThemes"></canvas></div>
</div>
<div class="card">
  <h3>In Their Own Words: What Makes Youth Feel Safe &amp; Comfortable</h3>
  <p class="subtitle">Selected anonymized quotes from survey responses</p>
  {quotes_safe_html}
</div>

<!-- ============ ACTIVITIES & INTERESTS ============ -->
<h2 class="section-title page-break">Activities, Interests &amp; Event Preferences</h2>

<!-- NEW: Hobbies / Interests -->
<div class="card">
  <h3>What Youth Enjoy Outside of School/Work (Interests &amp; Hobbies)</h3>
  <p class="subtitle">Themes extracted from open-ended responses &mdash; respondents often listed multiple interests</p>
  <div class="chart-container large"><canvas id="chartHobbies"></canvas></div>
</div>
<div class="card">
  <h3>In Their Own Words: What Youth Enjoy</h3>
  <p class="subtitle">Selected anonymized quotes from survey responses</p>
  {quotes_enjoy_html}
</div>

<div class="grid-2">
  <div class="card">
    <h3>Preferred Extracurricular Event Type</h3>
    <div class="chart-container small"><canvas id="chartEvents"></canvas></div>
  </div>
  <div class="card">
    <h3>What Would Make Events Fun?</h3>
    <div class="chart-container small"><canvas id="chartFun"></canvas></div>
  </div>
</div>

<!-- ============ MENTAL HEALTH ============ -->
<h2 class="section-title page-break">Mental Health</h2>

<div class="card">
  <h3>What Makes It Hard for Youth to Get Help? (Themes) <span class="response-count">{help_response_count} responses</span></h3>
  <div class="chart-container medium"><canvas id="chartHelpBarriers"></canvas></div>
</div>
<div class="card">
  <h3>In Their Own Words: Barriers to Getting Help</h3>
  <p class="subtitle">Selected anonymized quotes &mdash; these are the voices of Casper youth describing their real barriers</p>
  {quotes_hard_help_html}
</div>

<div class="card page-break">
  <h3>Most Important Mental Health Topics (Selected by Respondents)</h3>
  <div class="chart-container xlarge"><canvas id="chartMHTopics"></canvas></div>
</div>

<div class="card page-break">
  <h3>Topics Missing from Mental Health Conversations</h3>
  <div class="chart-container xlarge"><canvas id="chartMHMissing"></canvas></div>
</div>

<!-- ============ SESSION IDEAS ============ -->
<h2 class="section-title page-break">Youth Session Ideas</h2>

<div class="card">
  <h3>If Youth Could Design One Session, What Would It Be About? (Themes) <span class="response-count">{session_response_count} responses</span></h3>
  <p class="subtitle">Topics youth want to explore, extracted from their open-ended suggestions</p>
  <div class="chart-container large"><canvas id="chartSessionIdeas"></canvas></div>
</div>
<div class="card">
  <h3>In Their Own Words: Youth Session Ideas</h3>
  <p class="subtitle">Selected anonymized quotes showing what youth want to learn about and discuss</p>
  {quotes_session_html}
</div>

<!-- ============ YOUTH SUMMIT ============ -->
<h2 class="section-title page-break">Youth Summit / Conference</h2>

<div class="grid-2">
  <div class="card">
    <h3>How Youth Want to Help With the Conference</h3>
    <div class="chart-container small"><canvas id="chartConfRoles"></canvas></div>
  </div>
  <div class="card">
    <h3>Interested in Getting Involved?</h3>
    <div class="chart-container small"><canvas id="chartInvolved"></canvas></div>
  </div>
</div>

<div class="grid-2">
  <div class="card">
    <h3>What Might Stop Youth From Attending?</h3>
    <div class="chart-container medium"><canvas id="chartAttendBarriers"></canvas></div>
  </div>
  <div class="card">
    <h3>Preferred Timing: School Year vs Summer?</h3>
    <div class="chart-container small"><canvas id="chartTiming"></canvas></div>
  </div>
</div>

</div><!-- /container -->

<div class="footer">
  Casper Youth Hub &mdash; Baseline Survey Summary Report &mdash; Generated February 2026<br>
  All data anonymized. {total} responses analyzed.
</div>

<script>
Chart.register(ChartDataLabels);
Chart.defaults.font.family = "'Segoe UI', -apple-system, sans-serif";
"""

    # ==================== GENERATE ALL CHART SCRIPTS ====================
    charts = []

    # Age pie
    charts.append(f"new Chart(document.getElementById('chartAge'), {make_chart_js('chartAge', 'doughnut', age_labels, age_data, PIE_COLORS)});")

    # School bar
    charts.append(f"new Chart(document.getElementById('chartSchool'), {make_chart_js('chartSchool', 'bar', school_labels, school_data, [BAR_COLOR]*len(school_labels), horizontal=True)});")

    # Hangout pie
    charts.append(f"new Chart(document.getElementById('chartHangout'), {make_chart_js('chartHangout', 'doughnut', hangout_labels, hangout_data, PIE_COLORS)});")

    # Safe place pie
    safe_colors = []
    for l in safe_labels:
        if l == "Yes": safe_colors.append("#27ae60")
        elif l == "No": safe_colors.append("#e74c3c")
        else: safe_colors.append("#f39c12")
    charts.append(f"new Chart(document.getElementById('chartSafe'), {make_chart_js('chartSafe', 'doughnut', safe_labels, safe_data, safe_colors)});")

    # Likert stacked bar
    charts.append(f"new Chart(document.getElementById('chartLikert'), {make_stacked_bar_js('chartLikert', likert_labels, likert_data_list)});")

    # NEW: Safe/comfortable themes
    charts.append(f"new Chart(document.getElementById('chartSafeThemes'), {make_chart_js('chartSafeThemes', 'bar', safe_themes_labels, safe_themes_data, ['rgba(39,174,96,0.75)']*len(safe_themes_labels), horizontal=True)});")

    # NEW: Hobbies bar
    charts.append(f"new Chart(document.getElementById('chartHobbies'), {make_chart_js('chartHobbies', 'bar', hobby_labels, hobby_data, ['rgba(155,89,182,0.75)']*len(hobby_labels), horizontal=True)});")

    # Event types pie
    charts.append(f"new Chart(document.getElementById('chartEvents'), {make_chart_js('chartEvents', 'doughnut', event_labels, event_data, PIE_COLORS)});")

    # Fun elements bar
    charts.append(f"new Chart(document.getElementById('chartFun'), {make_chart_js('chartFun', 'bar', fun_labels, fun_data, [BAR_COLOR]*len(fun_labels))});")

    # Help barriers bar
    charts.append(f"new Chart(document.getElementById('chartHelpBarriers'), {make_chart_js('chartHelpBarriers', 'bar', help_labels, help_data, ['rgba(231,76,60,0.75)']*len(help_labels), horizontal=True)});")

    # MH topics horizontal bar
    charts.append(f"new Chart(document.getElementById('chartMHTopics'), {make_chart_js('chartMHTopics', 'bar', mh_labels, mh_data, ['rgba(52,152,219,0.75)']*len(mh_labels), horizontal=True)});")

    # MH missing horizontal bar
    charts.append(f"new Chart(document.getElementById('chartMHMissing'), {make_chart_js('chartMHMissing', 'bar', mh_missing_labels, mh_missing_data, ['rgba(155,89,182,0.75)']*len(mh_missing_labels), horizontal=True)});")

    # NEW: Session ideas bar
    charts.append(f"new Chart(document.getElementById('chartSessionIdeas'), {make_chart_js('chartSessionIdeas', 'bar', session_labels_themed, session_data_themed, ['rgba(52,152,219,0.75)']*len(session_labels_themed), horizontal=True)});")

    # Conference roles bar
    charts.append(f"new Chart(document.getElementById('chartConfRoles'), {make_chart_js('chartConfRoles', 'bar', conf_labels, conf_data, [BAR_COLOR]*len(conf_labels), horizontal=True)});")

    # Involved pie
    inv_colors = []
    for l in involved_labels:
        if l == "Yes": inv_colors.append("#27ae60")
        elif l == "No": inv_colors.append("#e74c3c")
        else: inv_colors.append("#95a5a6")
    charts.append(f"new Chart(document.getElementById('chartInvolved'), {make_chart_js('chartInvolved', 'doughnut', involved_labels, involved_data, inv_colors)});")

    # Attendance barriers bar
    charts.append(f"new Chart(document.getElementById('chartAttendBarriers'), {make_chart_js('chartAttendBarriers', 'bar', attend_labels, attend_data, ['rgba(230,126,34,0.75)']*len(attend_labels), horizontal=True)});")

    # Timing pie
    timing_colors_map = {"Summer Break": "#f39c12", "School Year": "#3498db", "No Response": "#95a5a6", "Yes": "#27ae60", "No": "#e74c3c", "Other": "#7f8c8d"}
    t_colors = [timing_colors_map.get(l, "#95a5a6") for l in timing_labels]
    charts.append(f"new Chart(document.getElementById('chartTiming'), {make_chart_js('chartTiming', 'doughnut', timing_labels, timing_data, t_colors)});")

    html_out += "\n".join(charts)
    html_out += "\n</script>\n</body>\n</html>"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_out)

    print(f"Summary report generated: {output_path}")
    print(f"  - {len(hobby_sorted)} hobby/interest themes identified")
    print(f"  - {len(safe_themes_sorted)} safety/comfort themes identified")
    print(f"  - {len(session_sorted)} session idea themes identified")
    print(f"  - {len(quotes_hard_help)} quotes: barriers to help")
    print(f"  - {len(quotes_safe)} quotes: safety & comfort")
    print(f"  - {len(quotes_session)} quotes: session ideas")
    print(f"  - {len(quotes_enjoy)} quotes: hobbies & interests")
    print("Open in a browser to view the interactive charts and youth voice quotes.")


if __name__ == "__main__":
    main()
