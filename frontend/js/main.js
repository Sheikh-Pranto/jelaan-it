// Main frontend logic. All API data is inserted with textContent (never innerHTML)
// so that server content can never be interpreted as HTML (prevents XSS).

document.getElementById("year").textContent = new Date().getFullYear();

async function loadServices() {
  const grid = document.getElementById("serviceGrid");
  try {
    const services = await apiGet("/services/");
    grid.textContent = "";
    if (!services.length) {
      grid.textContent = "Services will be available soon.";
      return;
    }
    services.forEach((service) => {
      const card = document.createElement("article");
      card.className = "card";
      const icon = document.createElement("div");
      icon.className = "icon";
      icon.textContent = service.icon || "\u{1F4BB}";
      const title = document.createElement("h3");
      title.textContent = service.title;
      const text = document.createElement("p");
      text.textContent = service.short_description;
      card.append(icon, title, text);
      grid.appendChild(card);

      const select = document.getElementById("serviceSelect");
      const option = document.createElement("option");
      option.value = service.id;
      option.textContent = service.title;
      select.appendChild(option);
    });
  } catch (error) {
    grid.textContent = "Unable to load services right now. Please try again later.";
  }
}
loadServices();

async function loadContactInfo() {
  const list = document.getElementById("contactInfo");
  try {
    const info = await apiGet("/company/");
    list.textContent = "";
    const rows = [
      ["Email", info.email, `mailto:${info.email}`],
      ["Phone", info.phone, `tel:${info.phone.replace(/\s|-/g, "")}`],
      ["WhatsApp", info.whatsapp_number, `https://wa.me/${info.whatsapp_number.replace(/\D/g, "")}`],
      ["Customer care", info.customer_care_number, `tel:${info.customer_care_number.replace(/\s|-/g, "")}`],
      ["Address", info.address, null],
      ["Working hours", info.working_hours, null],
    ];
    rows.forEach(([label, value, href]) => {
      if (!value) return;
      const li = document.createElement("li");
      const strong = document.createElement("strong");
      strong.textContent = `${label}: `;
      li.appendChild(strong);
      if (href) {
        const a = document.createElement("a");
        a.href = href;
        a.textContent = value;
        a.rel = "noopener noreferrer";
        li.appendChild(a);
      } else {
        li.appendChild(document.createTextNode(value));
      }
      list.appendChild(li);
    });
  } catch (error) {
    list.textContent = "Contact details are temporarily unavailable.";
  }
}
loadContactInfo();

const form = document.getElementById("inquiryForm");
const statusBox = document.getElementById("formStatus");
const submitBtn = document.getElementById("submitBtn");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusBox.className = "";
  statusBox.textContent = "";
  const values = Object.fromEntries(new FormData(form).entries());
  values.service = values.service ? Number(values.service) : null;

  submitBtn.disabled = true;
  try {
    const result = await apiPost("/inquiries/", values);
    form.reset();
    statusBox.className = "ok";
    statusBox.textContent = result.detail;
  } catch (error) {
    statusBox.className = "error";
    if (error.status === 429) {
      statusBox.textContent = "Too many requests. Please try again later.";
    } else if (error.status === 400) {
      statusBox.textContent = "Please check your details and try again.";
    } else {
      statusBox.textContent = "Something went wrong. Please try again later.";
    }
  } finally {
    submitBtn.disabled = false;
  }
});

const navToggle = document.getElementById("navToggle");
const nav = document.getElementById("nav");
navToggle.addEventListener("click", () => {
  const open = nav.classList.toggle("open");
  navToggle.setAttribute("aria-expanded", String(open));
});
nav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => nav.classList.remove("open")));
