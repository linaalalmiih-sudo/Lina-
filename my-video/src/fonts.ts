import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

loadFont({
  family: "Playfair Display",
  url: staticFile("fonts/PlayfairDisplay-500-italic.woff2"),
  weight: "500",
  style: "italic",
});
for (const w of ["400", "600", "700", "800"]) {
  loadFont({
    family: "Montserrat",
    url: staticFile(`fonts/Montserrat-${w}-normal.woff2`),
    weight: w,
  });
}
