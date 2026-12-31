// Render the source and the prepared page as SVG images, and the font as
// text. White cutouts subtract the dark ink on this white reference page.
async ({ letter, source, prepared, font, size }) => {
  const image = async (uri) => {
    const image = new Image();
    image.src = uri;
    await image.decode();
    return image;
  };
  const [a, b, face] = await Promise.all([
    image(source),
    image(prepared),
    new FontFace("Test", "url(" + font + ")").load(),
  ]);
  document.fonts.add(face);
  const canvas = document.createElement("canvas");
  const scale = size / 1000;
  canvas.width = Math.ceil(a.naturalWidth * scale) + 4;
  canvas.height = Math.ceil(a.naturalHeight * scale) + 4;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const draw = (picture) => {
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    if (picture) {
      ctx.drawImage(picture, 2, 2, picture.naturalWidth * scale, picture.naturalHeight * scale);
    } else {
      ctx.font = size + "px Test";
      ctx.textRendering = "geometricPrecision";
      ctx.fillStyle = "#071622";
      ctx.fillText(letter, 2, 2 + 750 * scale);
    }
    return ctx.getImageData(0, 0, canvas.width, canvas.height).data;
  };
  const raw = draw(a);
  const delta = (next) => {
    let total = 0,
      change = 0;
    for (let i = 0; i < raw.length; i += 4) {
      total += 255 - raw[i];
      change += Math.abs(next[i] - raw[i]);
    }
    if (!total) throw Error("Empty image");
    return change / total;
  };
  const result = { svg: delta(draw(b)), font: delta(draw()) };
  document.fonts.delete(face);
  return result;
};
