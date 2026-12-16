
def calculate_schedule_summary(schedule):
    """Generate a summary of the daily schedule."""

    total_tasks = len(schedule)
    total_hours = 0
    longest_task = "N/A"
    longest_duration = 0

    for task in schedule:
        if isinstance(task, dict):
            name = task.get("task", "Unnamed Task")
            duration = task.get("duration", 0)
        else:
            name = getattr(task, "task", "Unnamed Task")
            duration = getattr(task, "duration", 0)

        try:
            duration = float(duration)
        except (TypeError, ValueError):
            duration = 0

        total_hours += duration

        if duration > longest_duration:
            longest_duration = duration
            longest_task = name

    return {
        "total_tasks": total_tasks,
        "total_hours": round(total_hours, 2),
        "longest_task": longest_task,
        "longest_duration": longest_duration
    }
