(() => {
  const desk = document.getElementById("the-local");
  if (!desk) return;
  const rows = [...desk.querySelectorAll("tbody tr")];
  const [film, original] = rows.map(row =>
    [...row.querySelectorAll("td")].flatMap(cell => cell.textContent.toLowerCase().split(", "))
  );
  const output = desk.querySelector("output");
  let beats = original.slice();
  let moves = 0;
  let audio;
  let playing;

  function printRow() {
    if (playing) playing.stop();
    rows[1].querySelectorAll("td").forEach((cell, i) => {
      const pair = beats.slice(2 * i, 2 * i + 2).join(", ");
      cell.textContent = pair[0].toUpperCase() + pair.slice(1);
    });
    const matched = film.every((beat, i) => beat === beats[i]);
    const count = moves === 1 ? "1 alteration" : moves + " alterations";
    output.textContent = matched
      ? "In time! Six beats together in " + count + "."
      : count + " · Hattie now plays " + beats.join(", ") + ".";
    desk.querySelector("#reset-row").disabled = moves === 0;
  }

  desk.querySelectorAll("[data-pair]").forEach(button => {
    button.addEventListener("click", () => {
      const i = Number(button.dataset.pair) * 2;
      [beats[i], beats[i + 1]] = [beats[i + 1], beats[i]];
      moves++;
      printRow();
    });
  });
  desk.querySelector("#shift-row").addEventListener("click", () => {
    beats.unshift(beats.pop());
    moves++;
    printRow();
  });
  desk.querySelector("#reset-row").addEventListener("click", () => {
    beats = original.slice();
    moves = 0;
    printRow();
  });

  // Set the whole strip on the audio clock. Each rest gets the full half second.
  function hear(part) {
    if (playing) playing.stop();
    audio = audio || new AudioContext();
    audio.resume();
    const rate = audio.sampleRate;
    const strip = audio.createBuffer(1, rate * 3, rate);
    const samples = strip.getChannelData(0);
    part.forEach((beat, index) => {
      if (beat === "rest") return;
      const tap = beat === "tap";
      const pitch = tap ? 195 : 523.25;
      for (let n = 0; n < rate / 2; n++) {
        const t = n / rate;
        const phase = 2 * Math.PI * pitch * t;
        const envelope = Math.min(t * 500, 1) * Math.exp(-(tap ? 56 : 12) * t);
        samples[index * rate / 2 + n] = envelope * (0.4 * Math.sin(phase) + 0.16 * Math.sin(phase * (tap ? 3.7 : 2)));
      }
    });
    playing = audio.createBufferSource();
    playing.buffer = strip;
    playing.connect(audio.destination);
    playing.start();
  }
  if (window.AudioContext) {
    desk.querySelectorAll("[data-hear]").forEach(button => {
      button.addEventListener("click", () => hear(button.dataset.hear === "0" ? film : beats));
    });
    desk.querySelector(".listening").hidden = false;
  }
  printRow();
  desk.querySelector(".rehearsal").hidden = false;
})();
