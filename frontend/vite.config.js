// kroje mają stałe nazwy, bo korzysta z nich też panel admina
const assetFileNames = ({ names }) => (names[0]?.endsWith(".woff2") ? "fonts/[name][extname]" : "assets/[name]-[hash][extname]");

export default {
  build: { rolldownOptions: { output: { assetFileNames } } },
  server: { proxy: { "/v1": "http://localhost:8000" } },
};
