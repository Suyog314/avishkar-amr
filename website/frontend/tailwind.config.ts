import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#f0f4f9",
          100: "#dce5f2",
          200: "#b8cbe4",
          600: "#1e3a5f",
          700: "#162d4c",
          800: "#0f213a",
          900: "#0a1628",
        },
        tealclinical: {
          50: "#effaf9",
          100: "#d6f2ef",
          500: "#0d9488",
          600: "#0f766e",
          700: "#115e59",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
