const tuner = document.querySelector('.band')
const frequencies = [...tuner.querySelectorAll('button')]
const observation = document.querySelector('#observation')
const entries = [
  ['03:40 UTC', observation.textContent],
  ['04:08 UTC', 'Anna sent the weather in a whisper. The wind had been leaning on her mast all night. I could hear the guy wires hum every time she let go of the key.'],
  ['04:25 UTC', 'Eleni came back with an idea for the dead air. We left both mics open until the first birds in Athens joined the wind above the lake.']
]

function tune(index) {
  const [time, note] = entries[index]
  frequencies.forEach((button, i) => button.setAttribute('aria-pressed', i === index))
  document.querySelector('#frequency').textContent = frequencies[index].textContent
  document.querySelector('#page-no').textContent = `${index + 1} of ${entries.length}`
  document.querySelector('time').textContent = time
  observation.textContent = note
}

frequencies.forEach((button, i) => button.addEventListener('click', () => tune(i)))
tuner.addEventListener('keydown', event => {
  if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return
  event.preventDefault()
  const step = event.key === 'ArrowRight' ? 1 : -1
  const next = (frequencies.indexOf(event.target) + step + frequencies.length) % frequencies.length
  frequencies[next].focus()
  tune(next)
})
