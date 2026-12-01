import axios from "axios";

export const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
});

export const track = (userId, productId, eventType, value=1, query="") =>
  API.post("/events", {user_id:userId, product_id:productId, event_type:eventType, value, query});
