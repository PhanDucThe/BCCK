function toggleProfileMenu() {
  const menu = document.getElementById("profile-menu");
  if (!menu) return;
  menu.classList.toggle("hidden");
}

window.addEventListener("click", function (e) {
  const menu = document.getElementById("profile-menu");
  if (!menu) return;
  if (!e.target.closest(".profile-menu-wrapper")) {
    menu.classList.add("hidden");
  }
});
