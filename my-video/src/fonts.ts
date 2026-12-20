import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

loadFont({
  family: "Playfair Display",
  url: staticFile("fonts/PlayfairDisplay-500-italic.woff2"),
  weight: "500",
  style: "italic",
});
loadFont({
  family: "Montserrat",
  url: staticFile("fonts/Montserrat-400-normal.woff2"),
  weight: "400",
});
loadFont({
  family: "Montserrat",
  url: staticFile("fonts/Montserrat-600-normal.woff2"),
  weight: "600",
});
