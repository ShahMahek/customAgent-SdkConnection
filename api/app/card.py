"""Fallback card: the agent builds the brief card itself (Build brief topic).
This only wraps a plain-text agent reply so the web app can always render a card.
"""


def text_to_card(text: str, title: str = "Meeting brief") -> dict:
    return {
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.5",
        "body": [
            {"type": "TextBlock", "text": title, "size": "Large", "weight": "Bolder", "wrap": True},
            {"type": "TextBlock", "text": text, "wrap": True},
        ],
    }
