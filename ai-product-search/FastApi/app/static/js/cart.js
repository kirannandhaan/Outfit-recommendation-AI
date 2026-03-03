function getCart() {
  return JSON.parse(localStorage.getItem("outfit_cart") || "[]");
}

function saveCart(items) {
  localStorage.setItem("outfit_cart", JSON.stringify(items));
}

function addToCart(item) {
  const items = getCart();
  items.push(item);
  saveCart(items);
  alert(`${item.name} added to cart`);
}

function renderCart() {
  const mount = document.getElementById("cart-items");
  if (!mount) return;

  const items = getCart();
  if (!items.length) {
    mount.innerHTML = "<p>Your cart is empty.</p>";
    return;
  }

  mount.innerHTML = `<div class="grid">${items.map((item) => `
    <article class="card">
      <img src="${item.image_url}" alt="${item.name}">
      <div>
        <h3>${item.name}</h3>
        <p>${item.category} | $${Number(item.price).toFixed(2)}</p>
      </div>
    </article>
  `).join("")}</div>`;
}
