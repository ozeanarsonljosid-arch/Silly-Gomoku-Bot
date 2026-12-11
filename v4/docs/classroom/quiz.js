document.querySelectorAll(".quiz").forEach((quiz) => {
  const answer = quiz.dataset.answer;
  const why = quiz.dataset.why || "";
  const feedback = quiz.querySelector(".feedback");

  quiz.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      if (quiz.dataset.done === "1") return;
      if (button.dataset.choice === answer) {
        button.classList.add("correct");
        feedback.textContent = "✓ 正确。" + (why ? " " + why : "");
        feedback.className = "feedback ok";
        quiz.dataset.done = "1";
      } else {
        button.classList.add("wrong");
        feedback.textContent = "✗ 再想想，回到上面那段读一遍。";
        feedback.className = "feedback no";
      }
    });
  });
});
