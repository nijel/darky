const navigation = document.querySelector(".site-nav");
const toggle = navigation.querySelector(".site-nav-toggle");
const wishlists = navigation.querySelector(".wishlist-menu");

toggle.hidden = false;

toggle.addEventListener("click", () => {
  const expanded = toggle.getAttribute("aria-expanded") === "true";
  toggle.setAttribute("aria-expanded", String(!expanded));
  if (expanded) {
    wishlists.open = false;
  }
});

document.addEventListener("click", (event) => {
  if (!wishlists.contains(event.target)) {
    wishlists.open = false;
  }
});

navigation.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") {
    return;
  }
  if (wishlists.open) {
    wishlists.open = false;
    wishlists.querySelector("summary").focus();
  } else if (
    toggle.getClientRects().length &&
    toggle.getAttribute("aria-expanded") === "true"
  ) {
    toggle.setAttribute("aria-expanded", "false");
    toggle.focus();
  }
});
