// Frontend config for API base URL.
//
// 1) Local dev default: http://127.0.0.1:5000
// 2) Production: set window.API_BASE_URL to your deployed backend URL (Render Web Service)
//
// Example (after backend deploy):
//   window.API_BASE_URL = "https://your-back.onrender.com";
//
// You can edit this file OR set <meta name="api-base" content="..."> in index.html.
window.API_BASE_URL = window.API_BASE_URL || "";
