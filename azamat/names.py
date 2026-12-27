"""Названия чатов: говорят по-русски, а написано часто латиницей или по-казахски («казак ютуб» = «Qazaq YouTube»)."""
import re

from places import norm, same_word, spoken

SAME = [  # как слышится -> как бывает написано
    ("ютуб ютюб ютьюб ютап", "YouTube"), ("продакшн продакшен продакшан продакшин продукшн", "Production"),
    ("казак казах казахский казакша", "Qazaq Қазақ Kazakh Казах"), ("казахстан казакстан", "Казахстан Kazakhstan Қазақстан Qazaqstan"),
    ("студия студио", "Studio"), ("ньюс", "News"), ("новости", "Новости News"), ("шортс шорт", "Shorts"),
    ("тикток", "TikTok"), ("инстаграм инстаграмм", "Instagram"), ("телеграм", "Telegram"), ("бизнес", "Business Бизнес"),
    ("клауд клод", "Claude"), ("бот", "Bot"), ("чат", "Chat Чат"), ("клуб", "Club Клуб"), ("маркет", "Market"), ("шоп", "Shop"),
    ("медиа", "Media"), ("груп групп", "Group"), ("онлайн", "Online"), ("видео", "Video"), ("фильм", "Film Фильм"),
    ("скул", "School"), ("дизайн", "Design"), ("диджитал", "Digital"), ("креатив", "Creative"), ("кз", "KZ"), ("тв", "TV"),
    ("ай", "AI"), ("криэйтор криейтор", "Creator"), ("контент", "Content"), ("алматы", "Almaty Алматы"), ("астана", "Astana")]
FORMS = {word: written.split() for heard, written in SAME for word in heard.split()}


def join(text):
    """Vosk иногда делит слова: «ю туб», «тик ток»."""
    text = re.sub(r"\bю (т[уюь]+б)\b", r"ю\1", text)
    return re.sub(r"\bтик ток\b", "тикток", re.sub(r"\bпрод акш[ея]?н\b", "продакшн", text))


def forms(word):
    if word in FORMS:
        return FORMS[word]
    near = [k for k in FORMS if len(k) > 4 and same_word(word, k) >= 0.8 and abs(len(k) - len(word)) < 3]
    return FORMS[near[0]] if near else []


def variants(name, translit):
    """Какими словами искать, по очереди."""
    words = join(name).split()
    out = [" ".join((forms(w) or [w])[0] for w in words), name]
    many = max([len(forms(w)) for w in words] or [0])
    for i in range(1, many):
        out.append(" ".join(forms(w)[min(i, len(forms(w)) - 1)] if forms(w) else w for w in words))
    out.append(" ".join((forms(w) or [translit(w)])[0] for w in words))
    if len(words) > 1:  # одно слово могли расслышать неверно, ищем по остальным
        out.append(" ".join((forms(w) or [w])[0] for w in words[1:]))
        out.append(" ".join((forms(w) or [w])[0] for w in words[:-1]))
    seen = []
    for item in out:
        if item and item.lower() not in [s.lower() for s in seen]:
            seen.append(item)
    return seen[:7]


def likeness(word, part, translit):
    options = [word, translit(word)] + [norm(f) for f in forms(word)] + [spoken(norm(f)) for f in forms(word)]
    return max(max(same_word(o, part), same_word(o, spoken(part))) for o in options)


def compare(name, title, translit):
    """0: другой чат, 1: похож, 2: название совпало целиком."""
    words = [w for w in join(name).split() if len(w) > 1]
    parts = [p for p in norm(title).split() if len(p) > 1]
    if not words or not parts:
        return 0
    hit = [w for w in words if max(likeness(w, p, translit) for p in parts) >= 0.75]
    if len("".join(hit)) < 0.65 * len("".join(words)):
        return 0
    back = all(max(likeness(w, p, translit) for w in words) >= 0.75 for p in parts)
    return 2 if len(hit) == len(words) and back else 1
