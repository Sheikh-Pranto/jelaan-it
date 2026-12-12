// Main frontend logic. All API data is inserted with textContent (never innerHTML)
// so that server content can never be interpreted as HTML (prevents XSS).

document.getElementById("year").textContent = new Date().getFullYear();



