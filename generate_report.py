#!/usr/bin/env python3
"""
Generate an anonymized, printable report from the Casper Youth Baseline Survey data.
Strips all personally identifiable information (names, phone numbers, emails, referral names).
Produces a clean HTML document with each response on its own page for easy printing.
"""

import csv
import html
import os

INPUT_FILE = "Casper Youth Baseline Survey (Responses) - Form Responses 1.csv"
OUTPUT_FILE = "Casper_Youth_Hub_Survey_Report.html"

# Columns to EXCLUDE (PII / identifying info)
EXCLUDE_COLUMNS = {
    "Name",
    "Phone Number",
    "Email",
    "Did anyone recommend this survey to you? if so who",
    "Did you receive this survey from a Youth Hub Representative? (If so, please specify who)",
}

# Friendly display names for remaining columns
DISPLAY_NAMES = {
    "Timestamp": "Date Submitted",
    "What makes it hard for people your age to get help for stress, anxiety, or depression?":
        "What makes it hard for people your age to get help for stress, anxiety, or depression?",
    "I can access youth events or programs in my community when I want to":
        "I can access youth events or programs in my community when I want to",
    "Where do you hang out in your free time?":
        "Where do you hang out in your free time?",
    "How old are you?": "Age Range",
    "Do you have a safe place to go besides home or school?":
        "Do you have a safe place to go besides home or school?",
    "Which type of extracurricular event would you be most likely to attend?":
        "Preferred extracurricular event type",
    "What do you personally enjoy outside of school/work?":
        "What do you personally enjoy outside of school/work?",
    "I feel I can be my authentic self without judgement in the Youth of Casper community":
        "I feel I can be my authentic self without judgement in the Youth of Casper community",
    "What school do you go to": "School",
    "I feel like I belong in Casper.": "I feel like I belong in Casper",
    "There are enough things for youth to do in Casper.":
        "There are enough things for youth to do in Casper",
    "I have trusted adults in my life.": "I have trusted adults in my life",
    "I feel safe in my community.": "I feel safe in my community",
    "Do you feel accepted in your community?": "Do you feel accepted in your community?",
    "What makes you feel safe and comfortable?":
        "What makes you feel safe and comfortable?",
    "What mental health topics are most important to you and your peers right now? Check all that apply ":
        "Most important mental health topics",
    "What mental health topics are most important to you and your peers right now? Check all that apply":
        "Most important mental health topics",
    "What topics you feel are missing from conversations about mental health? Check all that apply ":
        "Topics missing from mental health conversations",
    "What topics you feel are missing from conversations about mental health? Check all that apply":
        "Topics missing from mental health conversations",
    "If you could design one session yourself, what would it be about?":
        "If you could design one session, what would it be about?",
    "If you could help design and implement this conference, what would you like to do? Check all that apply":
        "How would you like to help design/implement this conference?",
    "What would make this event fun and engaging for youth":
        "What would make this event fun and engaging for youth?",
    "What might stop youth from attending an event like this?":
        "What might stop youth from attending an event like this?",
    "Would you be more likely to attend this summit during the school year or summer break? ":
        "Preferred timing: school year or summer break?",
    "Would you be more likely to attend this summit during the school year or summer break?":
        "Preferred timing: school year or summer break?",
    "If you are interested in getting involved in any capacity check yes":
        "Interested in getting involved?",
}

# Likert-scale questions (show as highlighted badge)
LIKERT_QUESTIONS = {
    "I can access youth events or programs in my community when I want to",
    "I feel I can be my authentic self without judgement in the Youth of Casper community",
    "I feel like I belong in Casper.",
    "There are enough things for youth to do in Casper.",
    "I have trusted adults in my life.",
    "I feel safe in my community.",
    "Do you feel accepted in your community?",
}

# Yes/No style questions
YESNO_QUESTIONS = {
    "Do you have a safe place to go besides home or school?",
    "If you are interested in getting involved in any capacity check yes",
}


def get_likert_class(value):
    """Return a CSS class based on likert scale value."""
    v = value.strip().lower()
    if v in ("strongly agree",):
        return "likert-strongly-agree"
    elif v in ("agree",):
        return "likert-agree"
    elif v in ("neutral",):
        return "likert-neutral"
    elif v in ("disagree",):
        return "likert-disagree"
    elif v in ("strongly disagree",):
        return "likert-strongly-disagree"
    return ""


def get_yesno_class(value):
    """Return a CSS class for yes/no answers."""
    v = value.strip().lower()
    if v == "yes":
        return "yesno-yes"
    elif v == "no":
        return "yesno-no"
    return ""


def format_timestamp(ts):
    """Convert timestamp to a cleaner date format."""
    if not ts:
        return ""
    try:
        parts = ts.split(" ")[0]  # Just the date part
        month, day, year = parts.split("/")
        return f"{int(month)}/{int(day)}/{year}"
    except Exception:
        return ts


def generate_html(rows, headers):
    """Generate the full HTML report."""

    # Filter headers to exclude PII columns
    display_headers = []
    for h in headers:
        h_stripped = h.strip()
        if h_stripped not in EXCLUDE_COLUMNS:
            display_headers.append(h)

    total_responses = len(rows)

    html_parts = []
    html_parts.append(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Casper Youth Hub - Baseline Survey Report</title>
<style>
  @page {{
    size: letter;
    margin: 0.6in;
  }}

  * {{
    box-sizing: border-box;
  }}

  body {{
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    font-size: 11px;
    line-height: 1.45;
    color: #1a1a1a;
    background: #fff;
    margin: 0;
    padding: 0;
  }}

  .cover-page {{
    page-break-after: always;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 100vh;
    text-align: center;
    padding: 2in 1in;
  }}

  .cover-page h1 {{
    font-size: 32px;
    color: #2c3e50;
    margin-bottom: 10px;
    font-weight: 700;
    letter-spacing: -0.5px;
  }}

  .cover-page h2 {{
    font-size: 20px;
    color: #5a6c7d;
    font-weight: 400;
    margin-bottom: 40px;
  }}

  .cover-page .meta {{
    font-size: 14px;
    color: #7f8c8d;
    margin-top: 20px;
  }}

  .cover-page .divider {{
    width: 80px;
    height: 3px;
    background: #3498db;
    margin: 30px auto;
    border-radius: 2px;
  }}

  .cover-page .stat {{
    font-size: 48px;
    font-weight: 700;
    color: #3498db;
    margin: 10px 0 5px 0;
  }}

  .cover-page .stat-label {{
    font-size: 16px;
    color: #7f8c8d;
    text-transform: uppercase;
    letter-spacing: 2px;
  }}

  .response-page {{
    page-break-after: always;
    padding: 0.2in 0;
    min-height: auto;
  }}

  .response-page:last-child {{
    page-break-after: avoid;
  }}

  .response-header {{
    background: linear-gradient(135deg, #2c3e50, #3498db);
    color: white;
    padding: 12px 20px;
    border-radius: 8px 8px 0 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}

  .response-header h2 {{
    margin: 0;
    font-size: 16px;
    font-weight: 600;
  }}

  .response-header .badge {{
    background: rgba(255,255,255,0.2);
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 11px;
  }}

  .response-body {{
    border: 1px solid #e0e0e0;
    border-top: none;
    border-radius: 0 0 8px 8px;
    padding: 0;
  }}

  .field {{
    padding: 8px 16px;
    border-bottom: 1px solid #f0f0f0;
    display: flex;
    gap: 12px;
  }}

  .field:last-child {{
    border-bottom: none;
  }}

  .field-label {{
    font-weight: 600;
    color: #34495e;
    min-width: 240px;
    max-width: 240px;
    font-size: 10.5px;
    padding-top: 2px;
    flex-shrink: 0;
  }}

  .field-value {{
    color: #2c3e50;
    flex: 1;
    word-wrap: break-word;
    overflow-wrap: break-word;
  }}

  .field-value.empty {{
    color: #bdc3c7;
    font-style: italic;
  }}

  /* Section grouping */
  .section-header {{
    background: #f8f9fa;
    padding: 6px 16px;
    font-weight: 700;
    font-size: 11px;
    color: #2c3e50;
    text-transform: uppercase;
    letter-spacing: 1px;
    border-bottom: 2px solid #3498db;
  }}

  /* Likert badges */
  .likert-badge {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 10px;
    font-size: 10.5px;
    font-weight: 600;
  }}

  .likert-strongly-agree {{
    background: #d4edda;
    color: #155724;
  }}

  .likert-agree {{
    background: #e8f5e9;
    color: #2e7d32;
  }}

  .likert-neutral {{
    background: #fff3cd;
    color: #856404;
  }}

  .likert-disagree {{
    background: #fde8e8;
    color: #c0392b;
  }}

  .likert-strongly-disagree {{
    background: #f8d7da;
    color: #721c24;
  }}

  .yesno-yes {{
    background: #d4edda;
    color: #155724;
  }}

  .yesno-no {{
    background: #fde8e8;
    color: #c0392b;
  }}

  /* Tags for multi-select */
  .tag {{
    display: inline-block;
    background: #eaf2f8;
    color: #2c3e50;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 10px;
    margin: 1px 2px;
    border: 1px solid #d4e6f1;
  }}

  /* Long text responses */
  .long-text {{
    background: #fafbfc;
    padding: 8px 12px;
    border-radius: 4px;
    border-left: 3px solid #3498db;
    margin: 4px 0;
    font-size: 10.5px;
    line-height: 1.5;
  }}

  /* Print styles */
  @media print {{
    body {{
      font-size: 10px;
    }}
    .response-page {{
      page-break-after: always;
      padding: 0;
    }}
    .cover-page {{
      min-height: auto;
      padding: 1.5in 0.5in;
    }}
  }}
</style>
</head>
<body>
""")

    # Cover page
    html_parts.append(f"""
<div class="cover-page">
  <h1>Casper Youth Hub</h1>
  <h2>Baseline Survey Report</h2>
  <div class="divider"></div>
  <div class="stat">{total_responses}</div>
  <div class="stat-label">Total Responses</div>
  <div class="divider"></div>
  <p class="meta">Anonymized Individual Response Data</p>
  <p class="meta">Survey Period: December 2025 &ndash; February 2026</p>
  <p class="meta" style="margin-top: 40px; font-size: 12px; color: #95a5a6;">
    All personally identifiable information (names, phone numbers, emails) has been removed.<br>
    Each page contains one complete survey response.
  </p>
</div>
""")

    # Define section groupings for better readability
    SECTIONS = [
        ("Demographics & Background", [
            "Timestamp",
            "How old are you?",
            "What school do you go to",
        ]),
        ("Community Access & Safety", [
            "I can access youth events or programs in my community when I want to",
            "Where do you hang out in your free time?",
            "Do you have a safe place to go besides home or school?",
            "I feel safe in my community.",
            "What makes you feel safe and comfortable?",
        ]),
        ("Belonging & Identity", [
            "I feel I can be my authentic self without judgement in the Youth of Casper community",
            "I feel like I belong in Casper.",
            "Do you feel accepted in your community?",
            "I have trusted adults in my life.",
        ]),
        ("Activities & Interests", [
            "There are enough things for youth to do in Casper.",
            "Which type of extracurricular event would you be most likely to attend?",
            "What do you personally enjoy outside of school/work?",
        ]),
        ("Mental Health", [
            "What makes it hard for people your age to get help for stress, anxiety, or depression?",
        ]),
        ("Mental Health Topics", [
            "What mental health topics are most important to you and your peers right now? Check all that apply ",
            "What mental health topics are most important to you and your peers right now? Check all that apply",
            "What topics you feel are missing from conversations about mental health? Check all that apply ",
            "What topics you feel are missing from conversations about mental health? Check all that apply",
        ]),
        ("Youth Summit / Conference", [
            "If you could design one session yourself, what would it be about?",
            "If you could help design and implement this conference, what would you like to do? Check all that apply",
            "What would make this event fun and engaging for youth",
            "What might stop youth from attending an event like this?",
            "Would you be more likely to attend this summit during the school year or summer break? ",
            "Would you be more likely to attend this summit during the school year or summer break?",
            "If you are interested in getting involved in any capacity check yes",
        ]),
    ]

    # Build a set of all section-included headers to check we don't miss any
    section_headers_set = set()
    for _, fields in SECTIONS:
        section_headers_set.update(fields)

    for idx, row in enumerate(rows):
        resp_num = idx + 1

        # Get age and school for the header badge
        age = ""
        school = ""
        for h in headers:
            hs = h.strip()
            if hs == "How old are you?":
                age = row.get(h, "").strip()
            if hs == "What school do you go to":
                school = row.get(h, "").strip()

        badge_text = ""
        if age:
            badge_text = f"Age: {age}"
            if school:
                badge_text += f" | {school}"

        html_parts.append(f"""
<div class="response-page">
  <div class="response-header">
    <h2>Response #{resp_num}</h2>
    <span class="badge">{html.escape(badge_text)}</span>
  </div>
  <div class="response-body">
""")

        seen_headers = set()

        for section_name, section_fields in SECTIONS:
            # Check if this section has any data
            has_data = False
            for field_key in section_fields:
                if field_key in row and row[field_key].strip():
                    has_data = True
                    break
                # Also check with leading/trailing spaces
                for h in headers:
                    if h.strip() == field_key.strip() and h in row and row[h].strip():
                        has_data = True
                        break

            html_parts.append(f'    <div class="section-header">{section_name}</div>')

            for field_key in section_fields:
                # Find the actual header key (might have trailing spaces)
                actual_key = None
                for h in headers:
                    if h.strip() == field_key.strip():
                        actual_key = h
                        break

                if actual_key is None or actual_key in seen_headers:
                    continue
                if actual_key.strip() in EXCLUDE_COLUMNS:
                    continue

                seen_headers.add(actual_key)
                value = row.get(actual_key, "").strip()

                # Get display name
                display_name = DISPLAY_NAMES.get(actual_key, DISPLAY_NAMES.get(actual_key.strip(), actual_key.strip()))

                # Format the value
                if not value:
                    value_html = '<span class="empty">No response</span>'
                elif actual_key.strip() == "Timestamp":
                    value_html = html.escape(format_timestamp(value))
                elif actual_key.strip() in LIKERT_QUESTIONS:
                    css_class = get_likert_class(value)
                    value_html = f'<span class="likert-badge {css_class}">{html.escape(value)}</span>'
                elif actual_key.strip() in YESNO_QUESTIONS:
                    css_class = get_yesno_class(value)
                    if css_class:
                        value_html = f'<span class="likert-badge {css_class}">{html.escape(value)}</span>'
                    else:
                        value_html = html.escape(value)
                elif "Check all that apply" in actual_key:
                    # Multi-select: render as tags
                    items = [i.strip() for i in value.split(",") if i.strip()]
                    value_html = " ".join(f'<span class="tag">{html.escape(item)}</span>' for item in items)
                elif "what would you like to do" in actual_key.lower():
                    items = [i.strip() for i in value.split(",") if i.strip()]
                    value_html = " ".join(f'<span class="tag">{html.escape(item)}</span>' for item in items)
                elif "What would make this event" in actual_key:
                    items = [i.strip() for i in value.split(",") if i.strip()]
                    value_html = " ".join(f'<span class="tag">{html.escape(item)}</span>' for item in items)
                elif len(value) > 120:
                    value_html = f'<div class="long-text">{html.escape(value)}</div>'
                else:
                    value_html = html.escape(value)

                html_parts.append(f"""    <div class="field">
      <div class="field-label">{html.escape(display_name)}</div>
      <div class="field-value">{value_html}</div>
    </div>""")

        html_parts.append("  </div>\n</div>")

    html_parts.append("\n</body>\n</html>")
    return "\n".join(html_parts)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(script_dir, INPUT_FILE)
    output_path = os.path.join(script_dir, OUTPUT_FILE)

    # Read CSV
    with open(input_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = list(reader)

    print(f"Read {len(rows)} survey responses.")
    print(f"Columns found: {len(headers)}")
    print(f"Excluding PII columns: {EXCLUDE_COLUMNS}")

    # Remove duplicate responses (same email submitted twice)
    seen_emails = set()
    unique_rows = []
    for row in rows:
        email = row.get("Email", "").strip().lower()
        if email and email in seen_emails:
            print(f"  Skipping duplicate response for email: {email[:3]}***")
            continue
        if email:
            seen_emails.add(email)
        unique_rows.append(row)

    print(f"After dedup: {len(unique_rows)} unique responses.")

    # Generate HTML
    report_html = generate_html(unique_rows, headers)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_html)

    print(f"\nReport generated: {output_path}")
    print(f"Total pages: {len(unique_rows) + 1} (1 cover + {len(unique_rows)} responses)")
    print("Open the HTML file in a browser and use Print (Ctrl+P / Cmd+P) to print or save as PDF.")


if __name__ == "__main__":
    main()
