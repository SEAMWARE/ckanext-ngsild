(function () {
  function copyResponse(event) {
    var button = event.target.closest("[data-ngsild-copy-target]");
    if (!button) {
      return;
    }

    var targetId = button.getAttribute("data-ngsild-copy-target");
    var target = document.getElementById(targetId);
    if (!target || !navigator.clipboard) {
      return;
    }

    navigator.clipboard.writeText(target.textContent || "").then(function () {
      button.dataset.originalLabel = button.dataset.originalLabel || button.innerHTML;
      button.innerHTML = '<i class="fa fa-check"></i> Copied';
      window.setTimeout(function () {
        button.innerHTML = button.dataset.originalLabel;
      }, 1200);
    });
  }

  document.addEventListener("click", copyResponse);
})();
