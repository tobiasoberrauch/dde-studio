import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relativer Base → funktioniert auf GitHub Pages (Unterpfad), Netlify/Vercel (Root) und lokal.
export default defineConfig({
  base: "./",
  plugins: [react()],
  server: { port: 7050 },
});
