from DB.models import Jump, JumpRating

RATING_EMOJI = {JumpRating.SAD: "😞", JumpRating.NEUTRAL: "😐", JumpRating.HAPPY: "😀"}


def compass_point(degrees: int) -> str:
    points = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return points[round(degrees / 45) % 8]


class ShareService:
    """Turns a jump into plain text that can be pasted into a chat or a post."""

    def format(self, jump: Jump) -> str:
        lines = [
            f"🪂 Jump #{jump.jump_number} – {jump.jump_date:%A %d %B %Y}",
            f"Location: {jump.location}",
            f"Type: {jump.jump_type.value}",
        ]
        if jump.altitude_ft is not None:
            lines.append(f"Altitude: {jump.altitude_ft:,} ft")
        if jump.equipment:
            lines.append(f"Equipment: {jump.equipment}")
        weather = self._weather_line(jump)
        if weather:
            lines.append(f"Weather: {weather}")
        if jump.rating is not None:
            lines.append(f"Rating: {RATING_EMOJI[jump.rating]} {jump.rating.value}")
        if jump.description:
            lines.extend(["", jump.description])
        return "\n".join(lines)

    @staticmethod
    def _weather_line(jump: Jump) -> str | None:
        report = jump.weather
        if report is None:
            return None
        parts = []
        if report.summary:
            parts.append(report.summary)
        if report.temperature_c is not None:
            parts.append(f"{report.temperature_c:.1f} °C")
        if report.wind_speed_kmh is not None:
            wind = f"wind {report.wind_speed_kmh:.0f} km/h"
            if report.wind_direction_deg is not None:
                wind += f" from {compass_point(report.wind_direction_deg)}"
            parts.append(wind)
        return ", ".join(parts) or None
