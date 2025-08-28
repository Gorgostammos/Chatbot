import json
import os
import re
import spacy
import random

nlp = spacy.load("nb_core_news_sm")

RESPONSES_FILE = "svar.json"
BACKUP_FILE = "svar_backup.json"

CATEGORIES = {
    "greeting": ["hei", "hallo", "god morgen", "hei på deg"],
    "farewell": ["ha det", "snakkes", "vi snakkes"],
    "feelings": ["hvordan har du det", "hvordan går det", "jeg er stressa", "jeg er nervøs"],
    "jokes": ["fortell en vits", "en til"],
    "gratitude": ["takk", "tusen takk"]
}

ALIASES = {
    "takk skal du ha": "takk",
    "mange takk": "takk",
    "fortell en til vits": "en til",
}

def load_responses():
    if os.path.exists(RESPONSES_FILE):
        try:
            with open(RESPONSES_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except json.JSONDecodeError as e:
            print(f"⚠️ Feil ved innlasting av {RESPONSES_FILE}: {e}")
            os.rename(RESPONSES_FILE, BACKUP_FILE)
            print(f"Ugyldig JSON er flyttet til {BACKUP_FILE}. Starter med tomt svarsett.")
            return {}
    return {}

def save_responses(responses):
    with open(RESPONSES_FILE, "w", encoding="utf-8") as file:
        json.dump(responses, file, indent=4, ensure_ascii=False)

def extract_keywords(message):
    doc = nlp(message)
    return [token.lemma_.lower() for token in doc if not token.is_stop and not token.is_punct]

def match_category(message):
    keywords = extract_keywords(message)
    for category, phrases in CATEGORIES.items():
        for phrase in phrases:
            phrase_keywords = extract_keywords(phrase)
            if any(word in keywords for word in phrase_keywords):
                return category
    return None

def detect_intent(message):
    message = message.lower()
    if "føler" in message or "trist" in message or "lei" in message:
        return "feelings"
    if "vits" in message:
        return "jokes"
    if re.match(r"^hva|hvordan|når|kan du", message):
        return "question"
    return None

def better_match(message, known_messages):
    input_keywords = set(extract_keywords(message))
    best_match = None
    highest_overlap = 0

    for known in known_messages:
        known_keywords = set(extract_keywords(known))
        overlap = len(input_keywords & known_keywords)
        if overlap > highest_overlap:
            highest_overlap = overlap
            best_match = known

    if highest_overlap > 0:
        return best_match
    return None

def get_response(message, responses, last_input=None):
    message = message.lower().strip()
    message = ALIASES.get(message, message)

    # 1) Direkte oppslag
    if message in responses:
        return responses[message]

    # 2) Regnestykker
    match = re.search(r"(\d+)\s*([\+\-\*/])\s*(\d+)", message)
    if match:
        a = int(match.group(1))
        operator = match.group(2)
        b = int(match.group(3))

        try:
            if operator == '+':
                result = a + b
                explanation = f"Hvis du har {a} epler og får {b} til, har du {result} epler totalt 🍎"
            elif operator == '-':
                result = a - b
                explanation = f"Hvis du har {a} kjeks og spiser {b}, har du {result} kjeks igjen 🍪"
            elif operator == '*':
                result = a * b
                explanation = f"Hvis du har {a} esker med {b} kuler i hver, har du {result} kuler totalt 🎯"
            elif operator == '/':
                if b == 0:
                    return "Du kan ikke dele på 0!"
                result = a / b
                explanation = f"Hvis du deler {a} godteri på {b} personer, får hver person {result} godteri 🍬"
            else:
                return "Ukjent regneoperator."
            return f"{a} {operator} {b} = {result}. {explanation}"
        except Exception as e:
            return f"Noe gikk galt med utregningen: {e}"

    # 3) Kategori-match
    matched_category = match_category(message) or detect_intent(message)
    if matched_category and matched_category in responses:
        response_list = responses[matched_category]
        if isinstance(response_list, list):
            return random.choice(response_list) + " (basert på kategori)"
        return response_list + " (basert på kategori)"

    # 4) Bedre token-basert fuzzy matching
    token_match = better_match(message, responses.keys())
    if token_match:
        return responses[token_match] + " (matchet via token-match)"

    # 5) Kontekstforslag
    if last_input and last_input in responses:
        return f"Mente du '{last_input}'? Jeg svarte da: '{responses[last_input]}'"

    # 6) Ukjent input – læringsmodus
    print("🤖 Jeg forstår ikke det ennå.")
    suggestion = input("📝 Hva ville vært et godt svar på det? (ENTER for å ignorere): ").strip()
    if suggestion:
        confirm = input(f"Vil du at jeg skal huske dette svaret for \"{message}\"? (ja/nei): ").strip().lower()
        if confirm == "ja":
            responses[message] = suggestion
            save_responses(responses)
            return f"Takk! Jeg har lagret svaret: {suggestion}"
    return "Skjønner ikke helt ennå, men jeg lærer! 🔄"

def start_chat():
    responses = load_responses()
    print("🤖 Hei!! Jermy klar til å hjelpe deg! Skriv 'ha det' for å avslutte.")
    last_input = None

    while True:
        user_input = input("\n> Du: ")
        if user_input.lower().strip() == "ha det":
            print(responses.get("ha det", "Ha det bra!"))
            break

        response = get_response(user_input, responses, last_input)
        print("Bot:", response)
        last_input = user_input.lower().strip()

if __name__ == "__main__":
    start_chat()
