class TodoList:
    def __init__(self):
        self.tasks = []

    def add_task(self, title):
        if title.strip() == "":
            raise ValueError("Task title cannot be empty")

        self.tasks.append({
            "title": title,
            "done": False
        })

    def complete_task(self, index):
        if index < 0 or index >= len(self.tasks):
            raise IndexError("Task does not exist")

        self.tasks[index]["done"] = True

    def remove_task(self, index):
        if index < 0 or index >= len(self.tasks):
            raise IndexError("Task does not exist")

        return self.tasks.pop(index)

    def get_pending_tasks(self):
        return [task for task in self.tasks if not task["done"]]

    def get_completed_tasks(self):
        return [task for task in self.tasks if task["done"]]