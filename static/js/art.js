// Draw a notebook excerpt at device resolution with the same pen vocabulary as real annotations.
export async function drawNotebook(canvas) {
  await document.fonts.load("24px Kalam");
  const g = canvas.getContext("2d");
  canvas.width = 1000;
  canvas.height = 440;
  g.scale(2, 2);
  const ink = "#243d46",
    red = "#b95139",
    sage = "#407968";
  function line(points, color, width = 1) {
    g.beginPath();
    g.moveTo(...points[0]);
    for (const p of points.slice(1)) g.lineTo(...p);
    g.strokeStyle = color;
    g.lineWidth = width;
    g.lineCap = "round";
    g.lineJoin = "round";
    g.stroke();
  }
  function words(txt, x, y, size, color) {
    g.fillStyle = color;
    g.font = size + "px Kalam";
    g.fillText(txt, x, y);
  }
  g.save();
  g.translate(95, 13);
  g.rotate(-0.059);
  g.shadowColor = "#233c372b";
  g.shadowBlur = 12;
  g.shadowOffsetY = 7;
  g.fillStyle = "#e3e0d5";
  g.fillRect(6, 5, 306, 196);
  g.fillStyle = "#fffdf4";
  g.fillRect(0, 0, 306, 196);
  g.shadowColor = "transparent";
  for (let y = 35; y < 196; y += 23)
    line(
      [
        [0, y],
        [306, y],
      ],
      "#cbd9d9",
      0.8,
    );
  line(
    [
      [32, 0],
      [32, 196],
    ],
    "#dfb4aa",
    0.9,
  );
  for (let y = 19; y < 190; y += 29) {
    g.fillStyle = "#e4e2d4";
    g.beginPath();
    g.arc(13, y, 3, 0, Math.PI * 2);
    g.fill();
  }
  g.fillStyle = "#e8c785b0";
  g.rotate(0.09);
  g.fillRect(111, -15, 74, 21);
  g.rotate(-0.09);
  words("Solve for x", 48, 31, 18, ink);
  words("3x + 8 = 20", 50, 66, 23, ink);
  words("3x = 20 + 8", 50, 99, 23, ink);
  line(
    [
      [203, 58],
      [208, 64],
      [220, 48],
    ],
    sage,
    2.4,
  );
  g.strokeStyle = red;
  g.lineWidth = 2.3;
  g.beginPath();
  g.ellipse(119, 92, 79, 17, -0.019, 0, Math.PI * 2);
  g.stroke();
  g.beginPath();
  g.moveTo(187, 100);
  g.bezierCurveTo(211, 105, 214, 118, 203, 131);
  g.stroke();
  line(
    [
      [201, 122],
      [202, 133],
      [210, 129],
    ],
    red,
    1.6,
  );
  words("Check this sign", 112, 155, 19, red);
  g.restore();
  g.save();
  g.translate(408, 51);
  g.rotate(0.4);
  g.fillStyle = "#29473c";
  g.fillRect(0, 0, 10, 115);
  g.fillStyle = "#80a88d";
  g.fillRect(1, 0, 3, 115);
  g.fillStyle = "#d7ae77";
  g.beginPath();
  g.moveTo(0, 115);
  g.lineTo(10, 115);
  g.lineTo(5, 132);
  g.fill();
  g.fillStyle = ink;
  g.beginPath();
  g.moveTo(3.1, 126);
  g.lineTo(6.9, 126);
  g.lineTo(5, 132);
  g.fill();
  g.fillStyle = "#dba398";
  g.fillRect(0, -10, 10, 11);
  g.fillStyle = "#a6ac9f";
  g.fillRect(0, -2, 10, 7);
  g.restore();
  line(
    [
      [51, 128],
      [49, 138],
    ],
    "#afbcab",
    1.5,
  );
  line(
    [
      [43, 134],
      [56, 132],
    ],
    "#afbcab",
    1.5,
  );
  words("π", 444, 161, 22, "#acb9aa");
}
