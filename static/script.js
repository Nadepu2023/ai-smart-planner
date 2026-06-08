document.addEventListener("DOMContentLoaded", function () {
    const form = document.querySelector("form");
    if (form) {
        form.addEventListener("submit", function () {
            const btn = form.querySelector("button[type='submit']");
            btn.textContent = "Planning your week...";
            btn.disabled = true;
        });
    }
});

function addTask() {
    const container = document.getElementById("task-container");

    const taskCard = document.createElement("div");

    taskCard.classList.add("task-card");

    taskCard.innerHTML = `
        <input type="text" name="task" placeholder="Task Name" required>

        <div class="due-row">
            <input type="date" name="due_date" required>
            <input type="time" name="due_time" value="23:59" required>
        </div>

        <input type="number" name="time" placeholder="Estimated Hours" required>

        <select name="difficulty">
            <option value="Easy">Easy</option>
            <option value="Medium">Medium</option>
            <option value="Hard">Hard</option>
        </select>
    `;

    container.appendChild(taskCard);
}