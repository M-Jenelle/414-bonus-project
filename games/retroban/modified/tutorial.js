const tutorial = document.getElementById("splash-screen");
tutorial.addEventListener("cancel", event => event.preventDefault());
tutorial.addEventListener("click", event => {
    const next = event.target.closest("[data-tutorial-next]");
    if (!next) return;
    const page = tutorial.querySelector(`[data-tutorial-page="${next.dataset.tutorialNext}"]`);
    tutorial.querySelector("[data-tutorial-page]:not([hidden])").hidden = true;
    page.hidden = false;
    tutorial.setAttribute("aria-labelledby", page.querySelector("h2").id);
    page.querySelector("button").focus();
});
