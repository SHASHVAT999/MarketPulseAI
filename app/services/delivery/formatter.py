from app.models.event import Event


class Formatter:
    """Builds notification messages."""

    @staticmethod
    def format_message(event: Event) -> str:
        published = "Unknown"
        if event.published_at:
            published = event.published_at.strftime("%Y-%m-%d %H:%M UTC")

        parts = [
            "🚨 MARKETPULSE AI\n",
            "",
            "Source:",
            event.source or "Unknown",
            "",
            "Country:",
            event.country or "Unknown",
            "",
            "Category:",
            event.category or "Unknown",
            "",
            "Published:",
            published,
            "",
            "Headline:",
            event.title,
        ]
        if event.link:
            parts.extend(["", "Link:", event.link])
        return "\n".join(parts)
