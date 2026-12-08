// Prevent double submissions on POST forms and support accessible drawer dismissal.
document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || (form.method || "").toLowerCase() !== "post") return;
    if (form.dataset.submitting === "true") {
        event.preventDefault();
        return;
    }
    form.dataset.submitting = "true";
    form.querySelectorAll("button[type=submit], input[type=submit]").forEach(function (button) {
        setTimeout(function () { button.disabled = true; }, 0);
        if (button.tagName === "BUTTON" && !button.classList.contains("nav-logout")) {
            button.dataset.label = button.textContent;
            button.textContent = "Please wait...";
        }
    });
});

window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-submitting=true]").forEach(function (form) {
        delete form.dataset.submitting;
        form.querySelectorAll("button[type=submit], input[type=submit]").forEach(function (button) {
            button.disabled = false;
            if (button.dataset.label) button.textContent = button.dataset.label;
        });
    });
});

// Close mobile navigation drawer on Escape or outside tap.
document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    document.querySelectorAll("details.nav-drawer[open]").forEach(function (drawer) {
        drawer.removeAttribute("open");
        var summary = drawer.querySelector("summary");
        if (summary) summary.focus();
    });
});

document.addEventListener("click", function (event) {
    document.querySelectorAll("details.nav-drawer[open]").forEach(function (drawer) {
        if (!drawer.contains(event.target)) {
            drawer.removeAttribute("open");
        }
    });
});
