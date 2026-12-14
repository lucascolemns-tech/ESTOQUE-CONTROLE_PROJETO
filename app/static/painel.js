const elements = {
  notice: document.querySelector("#notice"),
  productCount: document.querySelector("#product-count"),
  lowStockCount: document.querySelector("#low-stock-count"),
  orderCount: document.querySelector("#order-count"),
  productForm: document.querySelector("#product-form"),
  productSearch: document.querySelector("#product-search"),
  productsBody: document.querySelector("#products-body"),
  productsEmpty: document.querySelector("#products-empty"),
  orderForm: document.querySelector("#order-form"),
  orderProduct: document.querySelector("#order-product"),
  orderQuantity: document.querySelector("#order-quantity"),
  orderLines: document.querySelector("#order-lines"),
  orderLinesEmpty: document.querySelector("#order-lines-empty"),
  ordersBody: document.querySelector("#orders-body"),
  ordersEmpty: document.querySelector("#orders-empty"),
  editDialog: document.querySelector("#edit-dialog"),
  editForm: document.querySelector("#edit-form"),
};

const errorMessages = {
  duplicate_sku: "Já existe um produto cadastrado com esse código.",
  insufficient_stock: "Estoque insuficiente. Revise as quantidades e tente novamente.",
  product_not_found: "Um produto do pedido não foi encontrado. Atualize o catálogo e tente novamente.",
  order_not_found: "Esse pedido não foi encontrado.",
  validation_error: "Confira os campos informados. Alguns dados são inválidos.",
};

let products = [];
let orders = [];
let orderLines = [];

class ApiError extends Error {
  constructor(status, payload) {
    super(payload?.error?.message ?? "A solicitação não pôde ser concluída.");
    this.status = status;
    this.code = payload?.error?.code;
  }
}

async function request(path, options = {}) {
  const headers = options.body ? { "Content-Type": "application/json" } : {};
  const response = await fetch(path, { ...options, headers });
  const responseText = await response.text();
  let payload = null;

  if (responseText) {
    try {
      payload = JSON.parse(responseText);
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, payload);
  }
  return payload;
}

function showNotice(message, kind = "info") {
  elements.notice.textContent = message;
  elements.notice.className = `notice${kind === "info" ? "" : ` ${kind}`}`;
  elements.notice.hidden = !message;
}

function showError(error) {
  if (error instanceof ApiError) {
    const knownMessage = errorMessages[error.code];
    if (knownMessage) {
      showNotice(knownMessage, "error");
      return;
    }
    if (error.status === 404) {
      showNotice("O item solicitado não foi encontrado.", "error");
      return;
    }
    if (error.status === 409) {
      showNotice("Não foi possível concluir por causa de um conflito. Atualize os dados e tente novamente.", "error");
      return;
    }
    if (error.status === 422) {
      showNotice("Confira os campos informados e tente novamente.", "error");
      return;
    }
    if (error.status >= 500) {
      showNotice("O servidor não conseguiu concluir a operação. Tente novamente em instantes.", "error");
      return;
    }
  }
  showNotice("Não foi possível conectar à API. Confira se o serviço está disponível e tente novamente.", "error");
}

function createCell(value) {
  const cell = document.createElement("td");
  cell.textContent = value;
  return cell;
}

function formatMoney(decimalValue) {
  const [integerPart, decimalPart = "00"] = String(decimalValue).split(".");
  const groupedInteger = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `R$ ${groupedInteger},${decimalPart.padEnd(2, "0")}`;
}

function formatDate(dateValue) {
  const date = new Date(dateValue);
  if (Number.isNaN(date.getTime())) {
    return String(dateValue);
  }
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date);
}

function renderProducts() {
  const searchTerm = elements.productSearch.value.trim().toLocaleLowerCase("pt-BR");
  const visibleProducts = products.filter((product) => {
    const searchable = `${product.name} ${product.sku} ${product.description ?? ""}`;
    return searchable.toLocaleLowerCase("pt-BR").includes(searchTerm);
  });

  elements.productsBody.replaceChildren();
  elements.productsEmpty.hidden = visibleProducts.length > 0;

  for (const product of visibleProducts) {
    const row = document.createElement("tr");
    const productCell = document.createElement("td");
    const name = document.createElement("strong");
    name.textContent = product.name;
    productCell.append(name);
    if (product.description) {
      const description = document.createElement("small");
      description.textContent = product.description;
      productCell.append(description);
    }
    row.append(productCell, createCell(product.sku));

    const stockCell = document.createElement("td");
    const stock = document.createElement("span");
    stock.className = Number(product.stock_quantity) <= 3 ? "stock-pill low" : "stock-pill";
    stock.textContent = `${product.stock_quantity} un.`;
    stockCell.append(stock);
    row.append(stockCell, createCell(formatMoney(product.price)));

    const actionCell = document.createElement("td");
    const editButton = document.createElement("button");
    editButton.className = "table-action";
    editButton.type = "button";
    editButton.textContent = "Ver / editar";
    editButton.setAttribute("aria-label", `Consultar e editar ${product.name}`);
    editButton.addEventListener("click", () => openEditDialog(product.id));
    actionCell.append(editButton);
    row.append(actionCell);
    elements.productsBody.append(row);
  }
}

function renderProductOptions() {
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = "Selecione um produto";
  const options = products.map((product) => {
    const option = document.createElement("option");
    option.value = String(product.id);
    option.textContent = `${product.name} · ${product.stock_quantity} un. · ${formatMoney(product.price)}`;
    option.disabled = Number(product.stock_quantity) === 0;
    return option;
  });
  elements.orderProduct.replaceChildren(placeholder, ...options);
}

function renderOrderLines() {
  elements.orderLines.replaceChildren();
  elements.orderLinesEmpty.hidden = orderLines.length > 0;
  for (const line of orderLines) {
    const product = products.find((candidate) => candidate.id === line.product_id);
    const item = document.createElement("li");
    item.className = "order-line";
    const description = document.createElement("span");
    description.textContent = `${line.quantity} × ${product?.name ?? `Produto #${line.product_id}`}`;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "×";
    remove.setAttribute("aria-label", `Remover ${product?.name ?? "produto"} do pedido`);
    remove.addEventListener("click", () => {
      orderLines = orderLines.filter((current) => current.product_id !== line.product_id);
      renderOrderLines();
    });
    item.append(description, remove);
    elements.orderLines.append(item);
  }
}

function renderOrders() {
  elements.ordersBody.replaceChildren();
  elements.ordersEmpty.hidden = orders.length > 0;
  const productById = new Map(products.map((product) => [product.id, product]));

  for (const order of orders) {
    const row = document.createElement("tr");
    row.append(createCell(`#${order.id}`), createCell(formatDate(order.created_at)));
    const itemNames = order.items.map((item) => {
      const product = productById.get(item.product_id);
      const name = product?.name ?? `Produto #${item.product_id}`;
      return `${item.quantity} × ${name}`;
    });
    row.append(createCell(itemNames.join(", ")), createCell(formatMoney(order.total_amount)));
    elements.ordersBody.append(row);
  }
}

function renderSummary() {
  elements.productCount.textContent = new Intl.NumberFormat("pt-BR").format(products.length);
  elements.lowStockCount.textContent = new Intl.NumberFormat("pt-BR").format(
    products.filter((product) => Number(product.stock_quantity) <= 3).length,
  );
  elements.orderCount.textContent = new Intl.NumberFormat("pt-BR").format(orders.length);
}

async function refreshData() {
  const [productResult, orderResult] = await Promise.all([
    request("/api/v1/products?limit=100"),
    request("/api/v1/orders?limit=100"),
  ]);
  products = productResult.items;
  orders = orderResult.items;
  renderProducts();
  renderProductOptions();
  renderOrderLines();
  renderOrders();
  renderSummary();
}

async function openEditDialog(productId) {
  try {
    const product = await request(`/api/v1/products/${productId}`);
    const form = elements.editForm;
    form.elements.product_id.value = String(product.id);
    form.elements.sku.value = product.sku;
    form.elements.name.value = product.name;
    form.elements.description.value = product.description ?? "";
    form.elements.price.value = String(product.price);
    form.elements.stock_quantity.value = String(product.stock_quantity);
    elements.editDialog.showModal();
    form.elements.sku.focus();
  } catch (error) {
    showError(error);
  }
}

function formProductValues(form) {
  const formData = new FormData(form);
  return {
    sku: String(formData.get("sku")).trim(),
    name: String(formData.get("name")).trim(),
    description: String(formData.get("description")).trim() || null,
    price: String(formData.get("price")).trim(),
    stock_quantity: String(formData.get("stock_quantity")).trim(),
  };
}

elements.productForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submitButton = elements.productForm.querySelector("button[type='submit']");
  submitButton.disabled = true;
  try {
    await request("/api/v1/products", {
      method: "POST",
      body: JSON.stringify(formProductValues(elements.productForm)),
    });
    elements.productForm.reset();
    await refreshData();
    showNotice("Produto cadastrado com sucesso.", "success");
  } catch (error) {
    showError(error);
  } finally {
    submitButton.disabled = false;
  }
});

elements.editForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(elements.editForm);
  const productId = formData.get("product_id");
  const submitButton = elements.editForm.querySelector("button[type='submit']");
  submitButton.disabled = true;
  try {
    await request(`/api/v1/products/${productId}`, {
      method: "PATCH",
      body: JSON.stringify(formProductValues(elements.editForm)),
    });
    elements.editDialog.close();
    await refreshData();
    showNotice("Produto atualizado com sucesso.", "success");
  } catch (error) {
    showError(error);
  } finally {
    submitButton.disabled = false;
  }
});

document.querySelector("#add-order-line").addEventListener("click", () => {
  const productId = Number(elements.orderProduct.value);
  const quantity = Number(elements.orderQuantity.value);
  if (!productId || !Number.isInteger(quantity) || quantity < 1) {
    showNotice("Selecione um produto e informe uma quantidade válida.", "error");
    return;
  }

  const currentLine = orderLines.find((line) => line.product_id === productId);
  if (currentLine) {
    currentLine.quantity += quantity;
  } else {
    orderLines.push({ product_id: productId, quantity });
  }
  renderOrderLines();
  showNotice("");
});

elements.orderForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (orderLines.length === 0) {
    showNotice("Adicione pelo menos um produto ao pedido.", "error");
    return;
  }

  const submitButton = elements.orderForm.querySelector("button[type='submit']");
  submitButton.disabled = true;
  try {
    await request("/api/v1/orders", {
      method: "POST",
      body: JSON.stringify({ items: orderLines }),
    });
    orderLines = [];
    await refreshData();
    elements.orderForm.reset();
    elements.orderQuantity.value = "1";
    showNotice("Pedido criado. O estoque foi atualizado com sucesso.", "success");
  } catch (error) {
    showError(error);
  } finally {
    submitButton.disabled = false;
  }
});

elements.productSearch.addEventListener("input", renderProducts);
document.querySelector("#refresh-button").addEventListener("click", async () => {
  try {
    await refreshData();
    showNotice("Produtos e pedidos atualizados.", "success");
  } catch (error) {
    showError(error);
  }
});
document.querySelector("#close-edit").addEventListener("click", () => elements.editDialog.close());
document.querySelector("#cancel-edit").addEventListener("click", () => elements.editDialog.close());

refreshData().catch(showError);
