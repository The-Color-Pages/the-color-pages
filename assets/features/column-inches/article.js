(() => {
  const desk = document.getElementById("lost-dog-desk");
  if (!desk) return;
  const ad = desk.querySelector("textarea");
  const total = desk.querySelector("output");
  const reset = desk.querySelector("button");

  function quote() {
    const words = (ad.value.match(/\S+/g) || []).length;
    const cents = 69 * Math.max(15, words);
    total.textContent = words
      ? words + (words === 1 ? " word" : " words") + " · $" + (cents / 100).toFixed(2) + (words <= 15 ? " minimum" : " for one day")
      : "Enter a few words to get a price.";
    reset.disabled = ad.value === ad.defaultValue;
  }

  ad.addEventListener("input", quote);
  reset.addEventListener("click", () => {
    ad.value = ad.defaultValue;
    quote();
    ad.focus();
  });
  quote();
  desk.hidden = false;
})();
