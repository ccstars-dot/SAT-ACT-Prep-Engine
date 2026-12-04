import hashlib
import json
import os
import random
import time
from flask import Flask, jsonify, redirect, render_template_string, request, session, url_for  # type: ignore

app = Flask(__name__)
app.secret_key = "secure_cyber_sat_act_web_key"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "user_database.json")
QUESTION_BANK_VERSION = 4


@app.after_request
def disable_page_caching(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}


def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)


# --- OFFICIAL SECTION METADATA & SAT <-> ACT EQUIVALENTS ---
TEST_CONFIG = {
    "SAT": {
        "Reading & Writing (54 Qs / 64m)": {
            "time_seconds": 3840,
            "target_count": 54,
            "scale": "200–800",
            "skills": "Vocabulary in Context, Main Idea, Evidence & Data Tables, Grammar Conventions, Transitions, Rhetorical Synthesis",
            "equivalent": "Similar to ACT English (grammar/rhetoric) + ACT Reading (comprehension) + ACT Science (chart/data interpretation)",
        },
        "Math (44 Qs / 70m)": {
            "time_seconds": 4200,
            "target_count": 44,
            "scale": "200–800",
            "skills": "Linear Equations & Systems, Quadratics, Functions, Ratios/Percents, Statistics, Geometry & Trigonometry",
            "equivalent": "Similar to ACT Mathematics (shares ~80% core algebra, functions, geometry, and trig concepts)",
        },
    },
    "ACT": {
        "English (50 Qs / 35m)": {
            "time_seconds": 2100,
            "target_count": 50,
            "scale": "1–36",
            "skills": "Punctuation, Subject-Verb Agreement, Parallel Structure, Verb Tense, Modifiers, Conciseness & Organization",
            "equivalent": "Similar to SAT Reading & Writing (Standard English Conventions & Expression of Ideas)",
        },
        "Mathematics (45 Qs / 50m)": {
            "time_seconds": 3000,
            "target_count": 45,
            "scale": "1–36",
            "skills": "Algebra, Systems, Functions, Coordinate & Plane Geometry, Trigonometry, Logarithms, Matrices & Probability",
            "equivalent": "Similar to SAT Math (covers the same algebra/geometry/trig core, plus logarithms and matrices)",
        },
        "Reading (36 Qs / 40m)": {
            "time_seconds": 2400,
            "target_count": 36,
            "scale": "1–36",
            "skills": "Literary Narrative, Social Science, Humanities, Natural Science, Inference & Vocabulary in Context",
            "equivalent": "Similar to SAT Reading & Writing (Information & Ideas and Craft & Structure)",
        },
        "Science (40 Qs / 40m)": {
            "time_seconds": 2400,
            "target_count": 40,
            "scale": "1–36",
            "skills": "Data Representation (Tables/Trends), Research Summaries (Variables/Controls), Conflicting Viewpoints",
            "equivalent": "Similar to SAT Reading & Writing (Quantitative Evidence & Command of Evidence questions)",
        },
    },
}


# --- FULL-LENGTH QUESTION GENERATOR ---
def build_portion_questions(mode, portion_name, target_count):
    bank = []

    # 1. SAT READING & WRITING (54 Qs — 8 distinct SAT domains, including Data/Science tables like ACT)
    if mode == "SAT" and "Reading" in portion_name:
        sat_rw_templates = [
            # Craft & Structure: Words in Context
            (
                "The archive's nineteenth-century letters were once considered ______ because the ink had faded and the pages were fragile; recent multispectral imaging has finally allowed historians to read them.",
                "Which choice completes the text with the most logical and precise word?",
                ["indecipherable", "ubiquitous", "superfluous", "lucrative"],
                0,
            ),
            (
                "Rather than offering a ______ overview of the city's architecture, the guidebook focuses narrowly on twelve buildings constructed between 1920 and 1935.",
                "Which choice completes the text with the most logical and precise word?",
                ["comprehensive", "tentative", "reluctant", "ambiguous"],
                0,
            ),
            # Information & Ideas: Central Ideas & Details
            (
                "While historic preservation efforts traditionally prioritize physical architectural integrity, contemporary urban planning increasingly emphasizes cultural sustainability—integrating community memory and intangible heritage into zoning and revitalization frameworks.",
                "Which choice best states the main idea of the text?",
                [
                    "Modern urban planning includes cultural memory alongside physical preservation.",
                    "Historic preservation should focus exclusively on structural durability.",
                    "Intangible heritage is rarely considered in contemporary zoning laws.",
                    "Architectural integrity is no longer a factor in revitalization projects.",
                ],
                0,
            ),
            (
                "Researchers studying deep-sea hydrothermal vents discovered bacteria that thrive in total darkness by oxidizing hydrogen sulfide—a process known as chemosynthesis.",
                "According to the text, how do these bacteria survive without sunlight?",
                [
                    "By oxidizing hydrogen sulfide",
                    "By absorbing thermal radiation from magma",
                    "By consuming photosynthetic plankton",
                    "By entering dormant metabolic states",
                ],
                0,
            ),
            # Command of Evidence: Quantitative Data (mirrors ACT Science data tables)
            (
                "Water Clarity and Seagrass Coverage in Three Bays:\n"
                "• North Cove: Light Penetration 82% | Seagrass Coverage 68%\n"
                "• East Inlet: Light Penetration 54% | Seagrass Coverage 39%\n"
                "• South Harbor: Light Penetration 29% | Seagrass Coverage 14%\n\n"
                "A marine ecologist argues that submerged seagrass meadows require high water clarity to sustain dense coverage.",
                "Which choice best describes data from the table that support the ecologist's argument?",
                [
                    "North Cove had both the highest light penetration (82%) and the highest seagrass coverage (68%), whereas South Harbor had the lowest of both.",
                    "East Inlet had lower light penetration than South Harbor.",
                    "Seagrass coverage remained constant across all three bays regardless of light penetration.",
                    "South Harbor had higher seagrass coverage than North Cove.",
                ],
                0,
            ),
            # Command of Evidence: Textual
            (
                "A botanist concluded that seedlings exposed to brief morning light grow taller than seedlings receiving the same total duration of light late in the afternoon.",
                "Which finding from the botanist's experiment would best support this conclusion?",
                [
                    "Morning-light seedlings averaged 14.2 cm in height, whereas afternoon-light seedlings averaged 9.1 cm.",
                    "Both groups of seedlings received exactly 200 mL of water every morning.",
                    "All seedlings were planted in identical clay pots filled with the same soil mixture.",
                    "The greenhouse temperature was maintained at 22°C throughout the three-week trial.",
                ],
                0,
            ),
            # Craft & Structure: Text Structure and Purpose
            (
                "Unlike earlier trail maps that displayed only paved highways, the new regional atlas marks seasonal footpaths and elevation contours, enabling hikers to plan safe routes between remote villages.",
                "Which choice best describes the function of the text?",
                [
                    "It explains the practical advantages of a more detailed map.",
                    "It argues that paved highways should be closed to traffic.",
                    "It lists the printing techniques used to produce the atlas.",
                    "It compares hiking conditions across four different seasons.",
                ],
                0,
            ),
            # Expression of Ideas: Transitions
            (
                "Urban community gardens capture rainwater and reduce storm-water runoff into city drains. ______, their dense vegetation provides shade that lowers neighborhood air temperatures during summer heat waves.",
                "Which choice completes the text with the most logical transition?",
                ["Moreover,", "Instead,", "Nevertheless,", "Conversely,"],
                0,
            ),
            (
                "Early prototypes of the ceramic water filter successfully trapped large sediment particles; ______, laboratory tests revealed that the filter failed to remove dissolved heavy metals.",
                "Which choice completes the text with the most logical transition?",
                ["however,", "therefore,", "similarly,", "for instance,"],
                0,
            ),
            # Standard English Conventions: Boundaries & Form/Structure
            (
                "The first clinical trial produced a modest improvement in recovery time, ______ the second trial showed no measurable difference between the two groups.",
                "Which choice completes the text so that it conforms to the conventions of Standard English?",
                ["; however,", ", however", "however", "and;"],
                0,
            ),
            (
                "Equipped with high-resolution infrared sensors, ______ can detect subtle temperature variations across miles of forest canopy.",
                "Which choice completes the text so that it conforms to the conventions of Standard English?",
                [
                    "the newly launched environmental satellite",
                    "scientists using the new environmental satellite",
                    "subtle heat signatures are tracked by the satellite",
                    "the forest canopy is monitored by the satellite",
                ],
                0,
            ),
            # Expression of Ideas: Rhetorical Synthesis
            (
                "While researching a topic, a student has taken the following notes:\n"
                "• In 2023, the City Museum introduced free digital audio guides.\n"
                "• The guides feature two-minute interviews with curators and artists.\n"
                "• Exit surveys showed visitor satisfaction rose from 74% to 91% after the launch.\n\n"
                "The student wants to emphasize the impact of adding the audio guides.",
                "Which choice most effectively uses relevant information from the notes to accomplish this goal?",
                [
                    "After introducing curator-narrated audio guides in 2023, the City Museum saw visitor satisfaction climb from 74% to 91%.",
                    "The City Museum's digital audio guides contain two-minute interviews with artists.",
                    "Before 2023, the City Museum conducted exit surveys of its visitors.",
                    "Curators and artists frequently discuss museum exhibits in short interviews.",
                ],
                0,
            ),
        ]
        while len(bank) < target_count:
            passage, question, choices, answer_idx = sat_rw_templates[len(bank) % len(sat_rw_templates)]
            choices = list(choices)
            correct = choices.pop(answer_idx)
            random.shuffle(choices)
            insert_at = random.randrange(4)
            choices.insert(insert_at, correct)
            letters = ["A", "B", "C", "D"]
            bank.append({
                "passage": passage,
                "question": question,
                "options": list(zip(letters, choices)),
                "answer": letters[insert_at],
            })

    # 2. SAT MATH (44 Qs — 9 core SAT Math domains)
    elif mode == "SAT" and "Math" in portion_name:
        sat_topics = [
            "linear_model",
            "linear_systems",
            "graphs",
            "quadratic",
            "geometry",
            "trigonometry",
            "percent_data",
            "statistics",
            "function",
        ]
        while len(bank) < target_count:
            topic = sat_topics[len(bank) % len(sat_topics)]
            letters = ["A", "B", "C", "D"]

            if topic == "linear_model":
                rate = random.randint(15, 45)
                fee = random.randint(20, 80)
                hours = random.randint(3, 8)
                total_cost = rate * hours + fee
                correct = f"${total_cost}"
                choices = [correct, f"${rate * hours}", f"${total_cost + rate}", f"${fee * hours + rate}"]
                passage = (
                    f"A cybersecurity consultant charges an initial setup fee of ${fee} plus ${rate} per hour "
                    f"for network auditing. The total cost C(h) for h hours is modeled by C(h) = {rate}h + {fee}."
                )
                question = f"What is the total cost for a {hours}-hour audit?"

            elif topic == "linear_systems":
                x = random.randint(3, 11)
                y = random.randint(1, 9)
                sum_xy = x + y
                diff_xy = x - y
                correct = f"({x}, {y})"
                choices = [correct, f"({y}, {x})", f"({sum_xy}, {diff_xy})", f"({x + 1}, {y - 1})"]
                passage = f"System of linear equations:\n\n    x + y = {sum_xy}\n    x - y = {diff_xy}"
                question = "Which ordered pair (x, y) is the solution to the system?"

            elif topic == "graphs":
                slope = random.choice([-4, -3, -2, 2, 3, 4])
                intercept = random.randint(-8, 10)
                x = random.randint(-4, 5)
                y = slope * x + intercept
                correct = str(y)
                choices = [correct, str(slope + intercept), str(y + slope), str(-y)]
                passage = f"A line in the xy-plane is defined by the equation y = {slope}x + ({intercept})."
                question = f"What is the y-coordinate of the point on the line where x = {x}?"

            elif topic == "trigonometry":
                opposite, adjacent, hypotenuse = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
                correct = f"{opposite}/{hypotenuse}"
                choices = [correct, f"{adjacent}/{hypotenuse}", f"{opposite}/{adjacent}", f"{hypotenuse}/{opposite}"]
                passage = f"In a right triangle, the side opposite acute angle θ has length {opposite}, and the hypotenuse has length {hypotenuse}."
                question = "What is the value of sin(θ)?"

            elif topic == "statistics":
                base = random.randint(70, 85)
                scores = [base, base + 2, base + 4, base + 6, base + 18]
                median_val = scores[2]
                mean_val = sum(scores) // 5
                correct = str(median_val)
                choices = [correct, str(mean_val), str(scores[-1] - scores[0]), str(scores[1])]
                passage = f"Data set: {', '.join(map(str, scores))}"
                question = "What is the median of the data set?"

            elif topic == "quadratic":
                r1, r2 = random.sample(range(2, 9), 2)
                b_coef = -(r1 + r2)
                c_coef = r1 * r2
                correct = f"x = {r1} and x = {r2}"
                choices = [correct, f"x = -{r1} and x = -{r2}", f"x = {r1 + r2} and x = {c_coef}", f"x = {r1} and x = -{r2}"]
                passage = f"Quadratic equation:\n\n    x² - {abs(b_coef)}x + {c_coef} = 0"
                question = "What are the solutions to the given equation?"

            elif topic == "geometry":
                triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)]
                leg1, leg2, hyp = random.choice(triples)
                correct = f"{hyp} cm"
                choices = [correct, f"{leg1 + leg2} cm", f"{hyp + 2} cm", f"{leg2 - leg1} cm"]
                passage = f"In right triangle ABC, angle B measures 90°, AB = {leg1} cm, and BC = {leg2} cm."
                question = "What is the length, in centimeters, of hypotenuse AC?"

            elif topic == "percent_data":
                orig_price = random.choice([80, 120, 150, 200, 250])
                pct_off = random.choice([15, 20, 25, 30])
                final_price = int(orig_price * (1 - pct_off / 100))
                correct = f"${final_price}"
                choices = [correct, f"${orig_price - pct_off}", f"${int(orig_price * (pct_off / 100))}", f"${final_price + 10}"]
                passage = f"An annual software license normally costs ${orig_price}. During a student discount event, the price is reduced by {pct_off}%."
                question = "What is the discounted price of the license?"

            else:  # function
                m = random.randint(2, 4)
                k = random.randint(3, 11)
                val = random.randint(2, 5)
                ans = m * (val**2) - k
                correct = str(ans)
                choices = [correct, str(m * val - k), str((m * val) ** 2 - k), str(ans + k)]
                passage = f"The function f is defined by f(x) = {m}x² - {k}."
                question = f"What is the value of f({val})?"

            random.shuffle(choices)
            bank.append({
                "passage": passage,
                "question": question,
                "options": list(zip(letters, choices)),
                "answer": letters[choices.index(correct)],
            })

    # 3. ACT ENGLISH (50 Qs — Grammar, Punctuation, Parallelism, Conciseness)
    elif mode == "ACT" and "English" in portion_name:
        grammar_templates = [
            ("The cybersecurity analysts reviewed the firewall logs, and they quickly isolated the threat.", "logs and quickly isolated", "logs, and they quickly isolated", "logs; quickly isolating", "logs: and isolated quickly"),
            ("Neither the lead engineer nor the developers was aware of the server outage.", "were aware", "was aware", "is aware", "has been aware"),
            ("Each of the student programmers have submitted their final code repository.", "has submitted", "have submitted", "are submitting", "were submitting"),
            ("The collection of field notes were stored in a climate-controlled room.", "was stored", "were stored", "are stored", "have stored"),
            ("After reviewing the survey results, the researchers revised the questions.", "NO CHANGE (After reviewing)", "To review", "The survey results reviewing", "While the survey results reviewed"),
            ("The telescope detected a faint signal, it was later confirmed by a second instrument.", "signal; it", "signal, it", "signal it", "signal: but it"),
            ("The new route is shorter than the previous route and it is also safer for cyclists.", "route and is also", "route, and it is also", "route; and it also", "route, also it is"),
            ("Because the sample size was small. The team repeated the experiment.", "small, the team", "small; because the team", "small the team", "small: and the team"),
            ("The editor checked the citations, corrected two dates, and the bibliography was reorganized.", "reorganized the bibliography", "the bibliography was reorganized", "reorganizing the bibliography", "and reorganized"),
            ("A group of volunteers, along with its coordinator, are preparing the garden for spring.", "is preparing", "are preparing", "were preparing", "have prepared"),
            ("The report describes how the wetlands filter water, support wildlife, and their role in reducing floods.", "reduce floods", "reducing floods", "they reduce floods", "floods are reduced"),
            ("The committee reached a decision after it had carefully considers each proposal.", "considered", "considers", "has considered", "will consider"),
        ]
        while len(bank) < target_count:
            sentence, correct, d1, d2, d3 = grammar_templates[len(bank) % len(grammar_templates)]
            choices = [correct, d1, d2, d3]
            random.shuffle(choices)
            letters = ["A", "B", "C", "D"]
            bank.append({
                "passage": f'"{sentence}"',
                "question": "Choose the option that best improves grammar, punctuation, and conciseness:",
                "options": list(zip(letters, choices)),
                "answer": letters[choices.index(correct)],
            })

    # 4. ACT MATHEMATICS (45 Qs — 13 domains matching SAT Math + ACT Pre-Calculus/Matrices)
    elif mode == "ACT" and "Math" in portion_name:
        act_domains = [
            "word_problem_rates",
            "systems_algebra",
            "linear_equations",
            "functions",
            "coordinate_geometry",
            "coordinate_graphs",
            "plane_solid_geometry",
            "trigonometry",
            "logarithms_exponents",
            "number_quantity",
            "matrices_vectors",
            "probability_stats",
            "modeling",
        ]
        while len(bank) < target_count:
            domain = act_domains[len(bank) % len(act_domains)]
            letters = ["A", "B", "C", "D"]

            if domain == "word_problem_rates":
                speed1 = random.randint(45, 65)
                t1 = random.randint(2, 4)
                speed2 = random.randint(50, 75)
                t2 = random.randint(2, 3)
                total_dist = speed1 * t1 + speed2 * t2
                total_time = t1 + t2
                avg_speed = round(total_dist / total_time, 1)
                correct = f"{avg_speed} mph"
                choices = [correct, f"{round((speed1 + speed2) / 2, 1)} mph", f"{total_dist} mph", f"{round(avg_speed + 4.5, 1)} mph"]
                passage = f"A delivery truck travels at an average speed of {speed1} mph for {t1} hours, then at {speed2} mph for {t2} hours."
                question = "What is the truck's average speed, in miles per hour, for the entire trip?"

            elif domain == "systems_algebra":
                adult_p = random.randint(10, 15)
                student_p = random.randint(5, 8)
                adults = random.randint(12, 22)
                students = random.randint(24, 38)
                total_tickets = adults + students
                total_rev = adult_p * adults + student_p * students
                correct = f"{students} student tickets"
                choices = [correct, f"{adults} student tickets", f"{total_tickets - 10} student tickets", f"{students + 4} student tickets"]
                passage = f"At a robotics showcase, adult tickets cost ${adult_p} each and student tickets cost ${student_p} each. A total of {total_tickets} tickets were sold for ${total_rev}."
                question = "How many student tickets were sold?"

            elif domain == "linear_equations":
                x = random.randint(-8, 12)
                m = random.choice([2, 3, 4, 5, 7])
                b = random.randint(-12, 15)
                rhs = m * x + b
                correct = str(x)
                choices = [correct, str(x + 2), str(x - 3), str(-x)]
                passage = f"Linear equation: {m}x + ({b}) = {rhs}"
                question = "What is the value of x?"

            elif domain == "functions":
                a = random.choice([2, 3, 4, 5])
                b = random.randint(-8, 8)
                x = random.randint(-4, 6)
                y = a * x + b
                correct = str(y)
                choices = [correct, str(a + x + b), str(a * (x + b)), str(y + a)]
                passage = f"The function f is defined by f(x) = {a}x + ({b})."
                question = f"What is f({x})?"

            elif domain == "coordinate_geometry":
                x1, y1 = random.randint(-4, 4), random.randint(-4, 4)
                dx, dy = random.choice([(6, 8), (8, 6), (5, 12), (12, 5)])
                x2, y2 = x1 + dx, y1 + dy
                dist = int((dx**2 + dy**2) ** 0.5)
                correct = str(dist)
                choices = [correct, str(dx + dy), str(dist + 2), str(abs(dx - dy))]
                passage = f"In the standard (x, y) coordinate plane, point P is at ({x1}, {y1}) and point Q is at ({x2}, {y2})."
                question = "What is the distance, in coordinate units, between P and Q?"

            elif domain == "coordinate_graphs":
                slope = random.choice([-4, -3, -2, 2, 3, 4])
                intercept = random.randint(-6, 8)
                x = random.randint(-3, 5)
                y = slope * x + intercept
                correct = str(y)
                choices = [correct, str(slope + intercept), str(y + slope), str(-y)]
                passage = f"A line passes through (0, {intercept}) with slope {slope}: y = {slope}x + ({intercept})."
                question = f"What is the y-coordinate when x = {x}?"

            elif domain == "plane_solid_geometry":
                choice_sub = random.choice(["circle", "cylinder", "polygon"])
                if choice_sub == "circle":
                    r = random.randint(4, 10)
                    correct = f"{r**2}π sq cm"
                    choices = [correct, f"{2 * r}π sq cm", f"{r**2} sq cm", f"{4 * r}π sq cm"]
                    passage = f"A circular sensor plate has a diameter of {2 * r} centimeters."
                    question = "What is the area, in square centimeters, of the plate?"
                elif choice_sub == "cylinder":
                    r = random.randint(2, 5)
                    h = random.randint(4, 9)
                    vol = (r**2) * h
                    correct = f"{vol}π cubic in"
                    choices = [correct, f"{r * h}π cubic in", f"{2 * r * h}π cubic in", f"{vol * 2}π cubic in"]
                    passage = f"A cylindrical cooling tank has a radius of {r} inches and a height of {h} inches."
                    question = "What is the volume, in cubic inches, of the tank?"
                else:
                    sides = random.choice([5, 6, 8, 9, 10])
                    total_deg = (sides - 2) * 180
                    correct = f"{total_deg}°"
                    choices = [correct, f"{sides * 180}°", f"{(sides - 1) * 180}°", "360°"]
                    passage = f"A convex polygon has {sides} sides."
                    question = "What is the sum of the measures of its interior angles?"

            elif domain == "trigonometry":
                triples = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)]
                opp, adj, hyp = random.choice(triples)
                given_func = random.choice(["sin(θ)", "cos(θ)"])
                correct = f"{opp}/{adj}"
                choices = [correct, f"{adj}/{opp}", f"{opp}/{hyp}", f"{adj}/{hyp}"]
                given_val = f"{opp}/{hyp}" if given_func == "sin(θ)" else f"{adj}/{hyp}"
                passage = f"For an acute angle θ in a right triangle, {given_func} = {given_val}."
                question = "What is the value of tan(θ)?"

            elif domain == "logarithms_exponents":
                base = random.choice([2, 3, 4, 5])
                exp = random.randint(2, 4)
                val = base**exp
                correct = str(exp)
                choices = [correct, str(val // base), str(base), str(exp + 1)]
                passage = f"Evaluate the logarithmic expression:\n\n    log_{base}({val})"
                question = "Which of the following equals the expression above?"

            elif domain == "number_quantity":
                base = random.randint(2, 9)
                exponent = random.randint(2, 4)
                value = base ** exponent
                correct = str(value)
                choices = [correct, str(base * exponent), str(value + base), str(value // base)]
                passage = f"Evaluate {base} raised to the power of {exponent}."
                question = "What is the value of the expression?"

            elif domain == "matrices_vectors":
                a, b = random.randint(2, 6), random.randint(1, 5)
                c, d = random.randint(1, 4), random.randint(2, 7)
                det = a * d - b * c
                correct = str(det)
                choices = [correct, str(a * d + b * c), str(b * c - a * d), str(det + 4)]
                passage = f"The determinant of 2×2 matrix [[a, b], [c, d]] is ad - bc.\n\n    M = [[{a}, {b}], [{c}, {d}]]"
                question = "What is the determinant of matrix M?"

            elif domain == "modeling":
                fixed = random.randint(8, 30)
                per_item = random.randint(2, 9)
                quantity = random.randint(4, 12)
                total_cost = fixed + per_item * quantity
                correct = f"${total_cost}"
                choices = [correct, f"${per_item * quantity}", f"${fixed + quantity}", f"${total_cost + per_item}"]
                passage = f"A lab charges a fixed setup fee of ${fixed} plus ${per_item} for each sample processed."
                question = f"What is the total cost to process {quantity} samples?"

            else:  # probability_stats
                s1, s2, s3, s4 = random.randint(78, 86), random.randint(82, 89), random.randint(85, 92), random.randint(80, 88)
                target_avg = random.randint(87, 91)
                needed = target_avg * 5 - (s1 + s2 + s3 + s4)
                correct = str(needed)
                choices = [correct, str(target_avg), str(needed - 4), str(needed + 3)]
                passage = f"A student scored {s1}, {s2}, {s3}, and {s4} on her first four Calculus quizzes."
                question = f"What score must she earn on her fifth quiz to have an exact mean score of {target_avg}?"

            unique_choices = []
            for item in choices:
                if item not in unique_choices:
                    unique_choices.append(item)
            filler_num = 100
            while len(unique_choices) < 4:
                unique_choices.append(f"{filler_num} units")
                filler_num += 1

            random.shuffle(unique_choices)
            bank.append({
                "passage": passage,
                "question": question,
                "options": list(zip(letters, unique_choices)),
                "answer": letters[unique_choices.index(correct)],
            })

    # 5. ACT READING (36 Qs — Natural Science, Literary Narrative, Humanities, Social Science)
    elif mode == "ACT" and "Reading" in portion_name:
        reading_items = [
            ("[Natural Science] During a coastal survey, marine biologists tracked reef fish across three summer months and found that populations shifted toward deeper, cooler currents as surface temperatures rose by 2.5°C. The team plans to repeat the survey in winter.", "What did the researchers observe during the summer survey?", ["Fish shifted toward deeper water as surface water warmed.", "Fish migrated into warmer shallow lagoons.", "The survey showed no change in fish depth.", "The researchers stopped recording water temperature."], 0),
            ("[Literary Narrative] Mara arrived twenty minutes early at the train station, expecting an empty platform. Instead, she found the retired stationmaster recounting stories of the old coastal rail line to a small crowd. She set down her suitcase, took a seat on the wooden bench nearby, and missed her boarding announcement.", "What can reasonably be inferred about Mara?", ["She became absorbed in the stationmaster's stories.", "She worked as the stationmaster's supervisor.", "She deliberately planned to miss her train.", "She had already heard those stories many times."], 0),
            ("[Social Science] The first published draft of the town's nineteenth-century history relied exclusively on municipal council minutes. A later historian incorporated personal letters and diaries written by residents, revealing how working families experienced those same economic shifts.", "What was the primary effect of adding residents' letters?", ["It broadened the historical account with personal perspectives.", "It invalidated all official council records.", "It proved that the economic shifts never occurred.", "It condensed the town's history into a single decade."], 0),
            ("[Humanities] Throughout the keynote address, the expedition leader remained remarkably candid, openly discussing both the navigational breakthroughs and the logistical miscalculations that delayed the crew.", "As used in the passage, 'candid' most nearly means:", ["frank", "cautious", "brief", "ceremonial"], 0),
            ("[Social Science] At first, the museum volunteers worked independently, each cataloging a separate crate of unindexed letters. By late afternoon, however, they had merged their notes into a single cross-referenced database connecting correspondents across the entire archive.", "How does the passage characterize the volunteers' workflow?", ["It progressed from isolated tasks to a unified, coordinated resource.", "It ended before any letters were cataloged.", "It focused solely on repairing damaged storage crates.", "It was supervised directly by the letter writers."], 0),
            ("[Humanities] Architect Lina Bo Bardi designed the museum's massive concrete pillars to remain exposed rather than concealed behind plaster walls, turning structural load-bearing elements into defining visual features of the public plaza.", "Which statement best describes Bo Bardi's design choice?", ["The pillars fulfill both a structural and an aesthetic role.", "The pillars were added decades after initial construction.", "The building hides all load-bearing supports from view.", "The public plaza is closed to museum visitors."], 0),
        ]
        while len(bank) < target_count:
            passage, question, choices, correct_idx = reading_items[len(bank) % len(reading_items)]
            correct_text = choices[correct_idx]
            distractors = [choice for i, choice in enumerate(choices) if i != correct_idx]
            random.shuffle(distractors)
            shuffled = distractors[:]
            insert_at = random.randrange(4)
            shuffled.insert(insert_at, correct_text)
            letters = ["A", "B", "C", "D"]
            bank.append({
                "passage": passage,
                "question": question,
                "options": list(zip(letters, shuffled)),
                "answer": letters[insert_at],
            })

    # 6. ACT SCIENCE (40 Qs — Data Representation, Research Summaries, Conflicting Viewpoints)
    elif mode == "ACT" and "Science" in portion_name:
        science_items = [
            (
                "[Data Representation]\n"
                "Experiment: Algae Biomass vs. Light Intensity (7 Days)\n"
                "• Low Light (200 lux): 2.1 g\n"
                "• Medium Light (600 lux): 3.8 g\n"
                "• High Light (1,000 lux): 5.4 g\n"
                "All beakers received 500 mL of water and 5 mL of nutrient solution at 24°C.",
                "Which conclusion is best supported by the data?",
                [
                    "Algae biomass increased as light intensity increased under these conditions.",
                    "Water volume was the only variable that influenced algae growth.",
                    "Algae cannot survive at light intensities below 600 lux.",
                    "Algae biomass decreased as light intensity increased.",
                ],
                0,
            ),
            (
                "[Research Summaries]\n"
                "Two hypotheses were proposed for a decline in stream mayfly larvae:\n"
                "• Hypothesis 1: Elevated water temperature downstream reduces dissolved oxygen.\n"
                "• Hypothesis 2: Agricultural pesticide runoff after rainstorms is toxic to larvae.\n"
                "A researcher collects water and insect samples upstream and downstream of a farm immediately after rainfall.",
                "Which result would most directly support Hypothesis 2 over Hypothesis 1?",
                [
                    "Water temperature is identical at both sites, while pesticide concentrations are 10× higher and larvae counts 70% lower downstream.",
                    "Water temperature is 6°C warmer upstream in every season.",
                    "Mayfly larvae counts are identical upstream and downstream.",
                    "The farm reduces irrigation during dry summer months.",
                ],
                0,
            ),
            (
                "[Research Summaries]\n"
                "A student tests how nitrogen fertilizer concentration affects bean-plant height over 4 weeks. She uses the same bean variety, potting soil, pot diameter, light exposure, and watering schedule across all pots, varying only the fertilizer mass.",
                "Why did the student hold light, water, and soil constant?",
                [
                    "To isolate the effect of fertilizer concentration on plant height.",
                    "To ensure every plant reached the exact same final height.",
                    "To eliminate the need for a control group.",
                    "To test multiple independent variables simultaneously.",
                ],
                0,
            ),
            (
                "[Data Representation]\n"
                "An environmental survey notes that years with higher recreational boat traffic on Clear Lake also recorded greater shoreline erosion. However, the survey did not record annual rainfall, storm wind speeds, or water-level changes.",
                "Which statement is most scientifically justified based on the survey?",
                [
                    "The correlation alone does not prove that boat traffic caused the shoreline erosion.",
                    "Boat traffic is proven to be the sole cause of shoreline erosion.",
                    "Shoreline erosion increases at a constant rate every year.",
                    "Storm wind speeds have no measurable effect on lake shorelines.",
                ],
                0,
            ),
            (
                "[Data Representation]\n"
                "A rigid, sealed steel cylinder containing 2.0 moles of nitrogen gas was heated from 20°C to 60°C. A pressure gauge attached to the cylinder recorded an increase from 100 kPa to 114 kPa.",
                "Which variable was held constant during this investigation?",
                ["Container volume", "Gas temperature", "Gas pressure", "Kinetic energy"],
                0,
            ),
            (
                "[Conflicting Viewpoints]\n"
                "• Model A predicts an alpine wildflower's range will shift 200 meters upslope over a decade as mean summer temperatures rise.\n"
                "• Model B predicts no upslope shift because the wildflower depends on mycorrhizal fungi found only in valley-floor soils.\n"
                "A 10-year field survey finds that while summer temperatures rose 1.2°C, the wildflower's upper elevation boundary did not change.",
                "The 10-year survey result is most consistent with which model?",
                [
                    "Model B, because the species' boundary remained unchanged despite warming.",
                    "Model A, because the species migrated 200 meters upslope.",
                    "Both models equally, because both predicted no boundary shift.",
                    "Neither model, because temperatures did not change.",
                ],
                0,
            ),
        ]
        while len(bank) < target_count:
            passage, question, choices, correct_idx = science_items[len(bank) % len(science_items)]
            correct_text = choices[correct_idx]
            distractors = [choice for i, choice in enumerate(choices) if i != correct_idx]
            random.shuffle(distractors)
            shuffled = distractors[:]
            insert_at = random.randrange(4)
            shuffled.insert(insert_at, correct_text)
            letters = ["A", "B", "C", "D"]
            bank.append({
                "passage": passage,
                "question": question,
                "options": list(zip(letters, shuffled)),
                "answer": letters[insert_at],
            })

    return bank


# --- HTML TEMPLATES ---
LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head><title>SAT/ACT Web Engine — Login</title>
<style>
  body { font-family: Arial, sans-serif; background: #f3f4f6; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
  .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); width: 350px; }
  input, button { width: 100%; padding: 10px; margin: 8px 0; box-sizing: border-box; border-radius: 5px; border: 1px solid #d1d5db; }
  button { background: #2563eb; color: white; border: none; font-weight: bold; cursor: pointer; }
</style></head>
<body>
  <div class="card">
    <h2 style="margin-top:0;">SAT / ACT Testing Engine</h2>
    <p style="color:#6b7280; font-size:13px; margin-top:-8px;">Sign in to start or resume your practice sections.</p>
    {% if msg %}<p style="color:#059669; font-size:14px;">{{ msg }}</p>{% endif %}
    {% if error %}<p style="color:#dc2626; font-size:14px;">{{ error }}</p>{% endif %}
    <form method="POST">
      <input type="text" name="username" placeholder="Username" required>
      <input type="password" name="password" placeholder="Password" required>
      <button type="submit" name="action" value="login">Sign In</button>
      <button type="submit" name="action" value="register" style="background:#10b981;">Create New Account</button>
    </form>
  </div>
</body></html>
"""

SETUP_HTML = """
<!DOCTYPE html>
<html>
<head><title>Select Portion</title>
<style>
  body { font-family: Arial, sans-serif; background: #f3f4f6; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }
  .card { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); width: 560px; }
  .header-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
  .logout-btn { background: #ef4444; color: white; padding: 6px 12px; border-radius: 5px; text-decoration: none; font-size: 13px; font-weight: bold; }
  select, button { width: 100%; padding: 10px; margin: 8px 0 12px 0; box-sizing: border-box; border-radius: 5px; border: 1px solid #d1d5db; }
  button { background: #2563eb; color: white; border: none; font-weight: bold; cursor: pointer; font-size: 15px; }
  .resume-box { background: #eff6ff; border: 1px solid #93c5fd; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
  .portion-info { background: #f8fafc; border: 1px solid #cbd5e1; padding: 12px; border-radius: 6px; margin-bottom: 14px; font-size: 13px; color: #334155; line-height: 1.5; }
  .equiv-tag { display: inline-block; background: #dbeafe; color: #1e40af; padding: 3px 8px; border-radius: 4px; font-weight: bold; margin-top: 6px; font-size: 12px; }
  .overview-table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 12px; }
  .overview-table th, .overview-table td { border: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
  .overview-table th { background: #f1f5f9; color: #1e293b; }
  .history-box { background: #f9fafb; border: 1px solid #e5e7eb; padding: 12px; border-radius: 8px; margin-top: 20px; font-size: 13px; }
</style>
<script>
  const testConfig = {{ test_config | tojson }};

  function updatePortions() {
    const mode = document.getElementById("mode").value;
    const pSelect = document.getElementById("portion");
    pSelect.innerHTML = "";
    Object.keys(testConfig[mode]).forEach(p => {
      const opt = document.createElement("option");
      opt.value = p;
      opt.textContent = p;
      pSelect.appendChild(opt);
    });
    updatePortionDetails();
  }

  function updatePortionDetails() {
    const mode = document.getElementById("mode").value;
    const portion = document.getElementById("portion").value;
    const meta = testConfig[mode][portion];
    const mins = Math.floor(meta.time_seconds / 60);

    document.getElementById("portion-details").innerHTML = `
      <strong>${mode} — ${portion}</strong><br>
      <strong>Questions:</strong> ${meta.target_count} &nbsp;|&nbsp;
      <strong>Time Limit:</strong> ${mins} mins &nbsp;|&nbsp;
      <strong>Score Scale:</strong> ${meta.scale}<br>
      <strong>Topics Covered:</strong> ${meta.skills}<br>
      <span class="equiv-tag">⇄ ${meta.equivalent}</span>
    `;

    let rows = "";
    Object.entries(testConfig[mode]).forEach(([name, info]) => {
      const highlight = name === portion ? 'style="background:#eff6ff; font-weight:bold;"' : '';
      rows += `<tr ${highlight}>
        <td>${name.split(" (")[0]}</td>
        <td>${info.target_count} Qs / ${Math.floor(info.time_seconds / 60)}m</td>
        <td>${info.equivalent.replace("Similar to ", "")}</td>
      </tr>`;
    });
    document.getElementById("all-portions-body").innerHTML = rows;
  }
</script>
</head>
<body onload="updatePortions()">
  <div class="card">
    <div class="header-row">
      <h2 style="margin:0;">Welcome, {{ user }}</h2>
      <a href="/logout" class="logout-btn">Log Out</a>
    </div>

    {% if saved_session %}
    <div class="resume-box">
      <strong style="color:#1e3a8a;">Saved Session Found!</strong>
      <p style="margin:6px 0; font-size:14px;">
        <strong>{{ saved_session.mode }}</strong> — {{ saved_session.portion }}<br>
        Progress: Question {{ saved_session.idx + 1 }} of {{ saved_session.questions|length }} ({{ saved_session.answers|length }} answered)<br>
        Time Remaining: {{ (saved_session.time_left // 60) }}m {{ (saved_session.time_left % 60) }}s
      </p>
      <form method="POST" action="/resume" style="margin:0;">
        <button type="submit" style="background:#10b981; margin:5px 0 0 0;">▶ Resume Saved Portion</button>
      </form>
    </div>
    {% endif %}

    <form method="POST">
      <label><strong>Grade Level:</strong></label>
      <select name="grade">
        <option>9th</option><option>10th</option><option selected>11th</option><option>12th</option>
      </select>

      <label><strong>Exam Mode:</strong></label>
      <select name="mode" id="mode" onchange="updatePortions()">
        <option value="SAT">Digital SAT (2 Portions)</option>
        <option value="ACT">ACT (4 Portions)</option>
      </select>

      <label><strong>Select Portion (Full Length):</strong></label>
      <select name="portion" id="portion" onchange="updatePortionDetails()"></select>

      <div id="portion-details" class="portion-info"></div>

      <button type="submit">Launch Selected Portion</button>
    </form>

    <div style="margin-top:15px;">
      <strong style="font-size:13px; color:#374151;">Section Comparison & Cross-Exam Equivalents:</strong>
      <table class="overview-table">
        <thead>
          <tr><th>Portion</th><th>Length</th><th>Cross-Exam Match</th></tr>
        </thead>
        <tbody id="all-portions-body"></tbody>
      </table>
    </div>

    {% if history %}
    <div class="history-box">
      <strong>Past Completed Portions:</strong>
      <ul style="margin: 8px 0 0 18px; padding: 0;">
        {% for item in history[-5:]|reverse %}
          <li style="margin-bottom:4px;">{{ item.mode }} {{ item.portion.split(' (')[0] }}: <strong>{{ item.correct }}/{{ item.total }}</strong> (Projected: {{ item.scaled }})</li>
        {% endfor %}
      </ul>
    </div>
    {% endif %}
  </div>
</body></html>
"""

TEST_HTML = """
<!DOCTYPE html>
<html>
<head><title>{{ mode }} — {{ portion }}</title>
<style>
  body { font-family: Arial, sans-serif; margin: 0; background: #f3f4f6; }
  .topbar { background: #1e3a8a; color: white; padding: 12px 25px; display: flex; justify-content: space-between; align-items: center; }
  .subbar { background: #e0e7ff; color: #1e3a8a; padding: 6px 25px; font-size: 12px; display: flex; justify-content: space-between; border-bottom: 1px solid #c7d2fe; }
  .container { display: flex; height: calc(100vh - 82px); padding: 15px; gap: 15px; box-sizing: border-box; position: relative; }
  .panel { flex: 1; background: white; padding: 25px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.1); overflow-y: auto; }
  .btn { padding: 10px 16px; background: #2563eb; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; }
  .top-btn { background: #3b82f6; color: white; border: none; padding: 6px 12px; border-radius: 5px; font-size: 13px; font-weight: bold; cursor: pointer; margin-left: 10px; }
  #pause-overlay { display: none; position: fixed; top: 54px; left: 0; width: 100%; height: calc(100vh - 54px); background: rgba(17, 24, 39, 0.95); color: white; z-index: 100; flex-direction: column; justify-content: center; align-items: center; }
</style>
<script>
  let secondsLeft = {{ time_left }};
  let isPaused = {{ 'true' if is_paused else 'false' }};

  function formatTime(sec) {
    let m = String(Math.floor(sec / 60)).padStart(2, '0');
    let s = String(sec % 60).padStart(2, '0');
    return m + ":" + s;
  }

  function startTimer() {
    document.getElementById("timer").textContent = formatTime(secondsLeft);
    setInterval(() => {
      if (!isPaused) {
        if (secondsLeft > 0) {
          secondsLeft--;
          document.getElementById("timer").textContent = formatTime(secondsLeft);
          document.getElementById("time_input").value = secondsLeft;
        } else {
          window.location.href = "/finish";
        }
      }
    }, 1000);
  }

  async function togglePause() {
    isPaused = !isPaused;
    const overlay = document.getElementById("pause-overlay");
    const btn = document.getElementById("pause-btn");
    const formData = new URLSearchParams();
    formData.set("action", isPaused ? "pause" : "resume");
    await fetch("/timer", { method: "POST", body: formData });
    if (isPaused) {
      overlay.style.display = "flex";
      btn.textContent = "▶ Resume";
      btn.style.background = "#10b981";
    } else {
      overlay.style.display = "none";
      btn.textContent = "⏸ Pause";
      btn.style.background = "#f59e0b";
    }
  }
</script>
</head>
<body onload="startTimer()">
  <div class="topbar">
    <div style="display:flex; align-items:center;">
      <strong>{{ mode }} | {{ portion }}</strong>
      <button type="button" id="pause-btn" class="top-btn" style="background:#f59e0b;" onclick="togglePause()">⏸ Pause</button>
    </div>
    <div>
      Answered: {{ answered }} / {{ total }} &nbsp;&nbsp;|&nbsp;&nbsp;
      <span id="timer" style="color:#fecdd3; font-size:18px; font-weight:bold;">--:--</span>
    </div>
  </div>
  <div class="subbar">
    <span><strong>⇄ Cross-Exam Match:</strong> {{ equivalent }}</span>
    <span><strong>Scale:</strong> {{ scale }}</span>
  </div>

  <!-- PAUSE SCREEN OVERLAY -->
  <div id="pause-overlay" style="display:{{ 'flex' if is_paused else 'none' }};">
    <h2>Test Paused</h2>
    <p style="color:#d1d5db; margin-bottom:25px;">Your timer is stopped. Resume when ready, or save and log out below.</p>
    <button type="button" class="btn" style="background:#10b981; font-size:16px; padding:12px 28px;" onclick="togglePause()">▶ Resume Portion</button>
  </div>

  <div class="container">
    <div class="panel">
      <h3 style="margin-top:0; color:#374151;">Question {{ idx + 1 }} of {{ total }}</h3>
      {% if update_available %}<div style="padding:12px; margin:12px 0; background:#fff7ed; border:1px solid #fdba74; border-radius:7px; color:#9a3412;"><strong>Practice update available.</strong> This saved section uses an older question set. Finish or save it, then start a new section to get the latest questions.</div>{% endif %}
      <p style="line-height:1.6; white-space: pre-line;">{{ q.passage }}</p>
      <p><strong>{{ q.question }}</strong></p>
    </div>
    <div class="panel" style="background:#f9fafb;">
      <h3 style="margin-top:0;">Select your response:</h3>
      <form method="POST">
        <input type="hidden" name="time_left" id="time_input" value="{{ time_left }}">
        {% for code, text in q.options %}
          <label style="display:block; margin: 14px 0; cursor:pointer;">
            <input type="radio" name="choice" value="{{ code }}" {% if saved == code %}checked{% endif %}> ({{ code }}) {{ text }}
          </label>
        {% endfor %}
        <div style="margin-top: 30px; display: flex; gap: 10px;">
          {% if idx > 0 %}
            <button type="submit" name="nav" value="prev" class="btn" style="background:#6b7280;">← Previous</button>
          {% endif %}
          <button type="submit" name="nav" value="next" class="btn" style="background:{{ '#10b981' if idx == total - 1 else '#2563eb' }};">
            {{ "Submit & Finish Portion" if idx == total - 1 else "Next →" }}
          </button>
        </div>
        <div style="margin-top: 15px; display: flex; gap: 8px;">
          <button type="submit" name="nav" value="save_exit" class="btn" style="background:#4b5563; flex:1; font-size:13px;">💾 Save & Exit to Menu</button>
          <button type="submit" name="nav" value="save_logout" class="btn" style="background:#dc2626; flex:1; font-size:13px;">💾 Save & Log Out</button>
        </div>
      </form>
    </div>
  </div>
</body></html>
"""


def persist_session_to_db():
    """Migrate an older cookie-based practice session into the database once."""
    if "user" in session and "questions" in session:
        db = load_db()
        user = session["user"]
        if user in db:
            db[user]["saved_session"] = {
                "mode": session["mode"],
                "portion": session["portion"],
                "questions": session["questions"],
                "time_left": session["time_left"],
                "idx": session.get("idx", 0),
                "answers": session.get("answers", {}),
                "question_bank_version": session.get("question_bank_version"),
            }
            save_db(db)
        for key in ("mode", "portion", "questions", "time_left", "idx", "answers", "question_bank_version"):
            session.pop(key, None)


def get_saved_test(user=None):
    user = user or session.get("user")
    if not user:
        return None
    return load_db().get(user, {}).get("saved_session")


def save_test_state(test_state, user=None):
    user = user or session.get("user")
    if not user:
        return
    db = load_db()
    if user in db:
        db[user]["saved_session"] = test_state
        save_db(db)


def clear_saved_test(user=None):
    user = user or session.get("user")
    if not user:
        return
    db = load_db()
    if user in db:
        db[user].pop("saved_session", None)
        save_db(db)


@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    msg = request.args.get("msg")
    if request.method == "GET":
        session.clear()

    if request.method == "POST":
        db = load_db()
        u = request.form["username"].strip()
        p = request.form["password"].strip()
        if request.form["action"] == "register":
            if u in db:
                error = "Username already exists."
            else:
                db[u] = {
                    "password": hash_password(p),
                    "high_score": 0,
                    "history": [],
                }
                save_db(db)
                session.clear()
                session["user"] = u
                return redirect(url_for("setup"))
        else:
            if u in db and db[u]["password"] == hash_password(p):
                session.clear()
                session["user"] = u
                return redirect(url_for("setup"))
            error = "Invalid credentials."
    return render_template_string(LOGIN_HTML, error=error, msg=msg)


@app.route("/logout")
def logout():
    persist_session_to_db()
    session.clear()
    return redirect(
        url_for("login", msg="Logged out safely. Your progress is saved!")
    )


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if "user" not in session:
        return redirect(url_for("login"))
    db = load_db()
    user_record = db.get(session["user"], {})
    saved_session = get_saved_test(session["user"])
    history = user_record.get("history", [])

    if request.method == "POST":
        mode = request.form["mode"]
        portion = request.form["portion"]
        cfg = TEST_CONFIG[mode][portion]

        save_test_state({
            "mode": mode,
            "portion": portion,
            "questions": build_portion_questions(mode, portion, cfg["target_count"]),
            "time_left": cfg["time_seconds"],
            "idx": 0,
            "answers": {},
            "question_bank_version": QUESTION_BANK_VERSION,
        })
        return redirect(url_for("test"))

    return render_template_string(
        SETUP_HTML,
        user=session["user"],
        saved_session=saved_session,
        history=history,
        test_config=TEST_CONFIG,
    )


@app.route("/resume", methods=["POST"])
def resume():
    if "user" not in session:
        return redirect(url_for("login"))
    saved = get_saved_test(session["user"])
    if not saved:
        return redirect(url_for("setup"))
    return redirect(url_for("test"))


@app.route("/test", methods=["GET", "POST"])
def test():
    if "user" not in session:
        return redirect(url_for("login"))

    exam = get_saved_test()
    if not exam:
        persist_session_to_db()
        exam = get_saved_test()
    if not exam or not exam.get("questions"):
        return redirect(url_for("setup"))

    questions = exam["questions"]
    exam["idx"] = max(0, min(int(exam.get("idx", 0)), len(questions) - 1))
    answers = exam.setdefault("answers", {})

    if not exam.get("deadline"):
        exam["deadline"] = time.time() + max(0, int(exam.get("time_left", 0)))

    if request.method == "POST":
        idx = exam["idx"]
        choice = request.form.get("choice")
        if choice:
            answers[str(idx)] = choice

        remaining = max(0, int(exam["deadline"] - (exam.get("paused_at") or time.time())))
        exam["time_left"] = remaining
        nav = request.form.get("nav")
        if nav == "save_logout":
            exam.pop("deadline", None)
            exam.pop("paused_at", None)
            save_test_state(exam)
            session.clear()
            return redirect(url_for("login", msg="Progress saved. Sign in to resume your section."))
        if nav == "save_exit":
            exam.pop("deadline", None)
            exam.pop("paused_at", None)
            save_test_state(exam)
            return redirect(url_for("setup"))
        if remaining <= 0 or (nav == "next" and idx >= len(questions) - 1):
            save_test_state(exam)
            return redirect(url_for("finish"))
        if nav == "prev":
            exam["idx"] = max(0, idx - 1)
        elif nav == "next":
            exam["idx"] = min(len(questions) - 1, idx + 1)
        save_test_state(exam)
        return redirect(url_for("test"))

    remaining = max(0, int(exam["deadline"] - (exam.get("paused_at") or time.time())))
    if remaining <= 0:
        return redirect(url_for("finish"))
    exam["time_left"] = remaining
    save_test_state(exam)
    idx = exam["idx"]
    portion_meta = TEST_CONFIG.get(exam["mode"], {}).get(exam["portion"], {})

    return render_template_string(
        TEST_HTML,
        mode=exam["mode"],
        portion=exam["portion"],
        equivalent=portion_meta.get("equivalent", ""),
        scale=portion_meta.get("scale", ""),
        q=questions[idx],
        idx=idx,
        total=len(questions),
        answered=len(answers),
        saved=answers.get(str(idx)),
        time_left=remaining,
        update_available=exam.get("question_bank_version") != QUESTION_BANK_VERSION,
        is_paused=bool(exam.get("paused_at")),
    )


@app.route("/timer", methods=["POST"])
def update_timer_state():
    if "user" not in session:
        return jsonify({"ok": False}), 401
    exam = get_saved_test()
    if not exam:
        return jsonify({"ok": False}), 404
    action = request.form.get("action")
    now = time.time()
    if action == "pause" and not exam.get("paused_at"):
        exam["paused_at"] = now
    elif action == "resume" and exam.get("paused_at"):
        exam["deadline"] += now - exam.pop("paused_at")
    save_test_state(exam)
    return jsonify({"ok": True})


@app.route("/finish")
def finish():
    if "user" not in session:
        return redirect(url_for("login"))
    exam = get_saved_test()
    if not exam or not exam.get("questions"):
        return redirect(url_for("setup"))

    questions = exam["questions"]
    answers = exam.get("answers", {})
    mode = exam.get("mode", "SAT")
    portion = exam.get("portion", "")
    total = len(questions)
    correct = sum(1 for i, question in enumerate(questions) if answers.get(str(i)) == question["answer"])
    pct = correct * 100 / total if total else 0
    scaled = int(200 + pct * 6) if mode == "SAT" else int(1 + pct * 0.35)

    db = load_db()
    user = session["user"]
    if user in db:
        db[user].pop("saved_session", None)
        db[user].setdefault("history", []).append({
            "mode": mode,
            "portion": portion,
            "correct": correct,
            "total": total,
            "scaled": scaled,
        })
        save_db(db)

    return f"""
    <body style="font-family:Arial; background:#f3f4f6; display:flex; justify-content:center; align-items:center; height:100vh; margin:0;">
      <div style="background:white; padding:35px; border-radius:10px; text-align:center; box-shadow:0 4px 12px rgba(0,0,0,0.1); width:400px;">
        <h2>{portion} Complete!</h2>
        <p>Answered: {len(answers)} / {total} &nbsp;|&nbsp; Correct: {correct} ({pct:.1f}%)</p>
        <h3 style="color:#2563eb;">Projected Section Score: {scaled}</h3>
        <a href="/setup" style="display:inline-block; margin-top:15px; padding:10px 20px; background:#2563eb; color:white; text-decoration:none; border-radius:5px; font-weight:bold;">&larr; Back to Portions Menu</a>
      </div>
    </body>
    """


if __name__ == "__main__":
    app.run(debug=True)
