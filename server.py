#!/usr/bin/env python3
import http.server
import socketserver

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
<title>Who Am I?</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #0a0a0a;
    color: #fff;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 28px 20px;
  }

  .screen { display: none; width: 100%; max-width: 440px; flex-direction: column; align-items: center; gap: 22px; }
  .screen.active { display: flex; }

  h1 { font-size: 2.6rem; font-weight: 900; letter-spacing: -0.02em; }
  .tagline { font-size: 1rem; color: #666; }

  .badge {
    background: #111;
    border: 1.5px solid #4a9eff;
    border-radius: 99px;
    padding: 6px 18px;
    font-size: 0.8rem;
    color: #4a9eff;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    font-weight: 600;
  }

  .instruction {
    font-size: 0.95rem;
    color: #888;
    line-height: 1.65;
  }
  .instruction strong { color: #ccc; }

  .card {
    background: #141414;
    border: 1.5px solid #2a2a2a;
    border-radius: 20px;
    padding: 36px 28px;
    width: 100%;
  }
  .card-label {
    font-size: 0.75rem;
    color: #555;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 14px;
  }
  .celeb-img {
    width: 150px;
    height: 150px;
    border-radius: 50%;
    object-fit: cover;
    object-position: top center;
    border: 3px solid #333;
    margin: 0 auto 18px;
    display: block;
    background: #1e1e1e;
  }
  .celeb-img.hidden { visibility: hidden; }
  .celeb-name {
    font-size: 2.1rem;
    font-weight: 800;
    line-height: 1.15;
    letter-spacing: -0.01em;
  }

  .btn {
    width: 100%;
    padding: 17px;
    border: none;
    border-radius: 14px;
    font-size: 1.05rem;
    font-weight: 700;
    cursor: pointer;
    transition: transform 0.1s, filter 0.1s;
  }
  .btn:active { transform: scale(0.97); filter: brightness(0.9); }
  .btn-blue  { background: #4a9eff; color: #000; }
  .btn-dark  { background: #1c1c1c; color: #fff; border: 1px solid #333; }
  .btn-ghost { background: transparent; color: #555; font-size: 0.9rem; font-weight: 500; padding: 10px; }

  /* Handover screen is blacked out */
  #handover { background: #000; position: fixed; inset: 0; max-width: none; padding: 40px 28px; justify-content: center; }
  #handover.active { display: flex; }

  .icon { font-size: 3.6rem; line-height: 1; }
  .divider { width: 100%; height: 1px; background: #1c1c1c; }

  /* Player count picker */
  .count-picker { display: flex; gap: 10px; justify-content: center; }
  .count-btn {
    width: 52px; height: 52px;
    border-radius: 12px;
    border: 1.5px solid #2a2a2a;
    background: #141414;
    color: #555;
    font-size: 1.2rem;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.15s;
  }
  .count-btn.active { border-color: #4a9eff; color: #fff; background: #0d1f33; }

  /* Playing screen */
  .rules-card {
    background: #141414;
    border: 1.5px solid #2a2a2a;
    border-radius: 16px;
    padding: 22px 20px;
    width: 100%;
    text-align: left;
  }
  .rules-card h3 { font-size: 0.85rem; color: #555; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 14px; }
  .rules-card ul { list-style: none; display: flex; flex-direction: column; gap: 10px; }
  .rules-card li { font-size: 0.92rem; color: #aaa; line-height: 1.4; }
  .rules-card li::before { content: "→ "; color: #4a9eff; }
  .divider { width: 100%; height: 1px; background: #1c1c1c; }
</style>
</head>
<body>

<!-- Welcome -->
<div id="welcome" class="screen active">
  <div class="icon">🎭</div>
  <div>
    <h1>Who Am I?</h1>
    <p class="tagline">The celebrity guessing game</p>
  </div>
  <div>
    <p class="instruction" style="margin-bottom:14px">How many players?</p>
    <div class="count-picker">
      <button class="count-btn active" onclick="setPlayers(2)">2</button>
      <button class="count-btn" onclick="setPlayers(3)">3</button>
      <button class="count-btn" onclick="setPlayers(4)">4</button>
      <button class="count-btn" onclick="setPlayers(5)">5</button>
      <button class="count-btn" onclick="setPlayers(6)">6</button>
    </div>
  </div>
  <p class="instruction">Each player is secretly assigned a character.<br>Figure out who <strong>you</strong> are by asking yes/no questions!</p>
  <button class="btn btn-blue" onclick="startGame()">Start Game</button>
</div>

<!-- Reveal (reused for each player) -->
<div id="reveal" class="screen">
  <div class="badge" id="reveal-badge">Player 1 of 2</div>
  <p class="instruction">This is your <strong>opponent's</strong> character.<br>Remember it, then pass the device.</p>
  <div class="card">
    <div class="card-label">Your opponent is…</div>
    <img class="celeb-img hidden" id="reveal-img" alt="">
    <div class="celeb-name" id="reveal-name"></div>
  </div>
  <button class="btn btn-blue" id="reveal-btn" onclick="goHandover()"></button>
  <button class="btn btn-ghost" onclick="reroll()">Don't know this person? Change</button>
</div>

<!-- Handover / Cover -->
<div id="handover" class="screen">
  <div class="icon">🔒</div>
  <h1 id="handover-title" style="font-size:2rem">Hand to Player 2</h1>
  <p class="instruction" style="color:#555">Previous player: look away!<br>Next player: tap the button below.</p>
  <button class="btn btn-blue" id="handover-btn" style="max-width:440px;width:100%" onclick="goNextReveal()"></button>
</div>

<!-- Playing -->
<div id="playing" class="screen">
  <div class="icon">🕵️</div>
  <h1>Game On!</h1>
  <p class="instruction">Take turns asking each other yes/no questions to figure out who <strong>you</strong> are.</p>
  <div class="rules-card">
    <h3>How to play</h3>
    <ul>
      <li>Ask one yes/no question per turn</li>
      <li>First to correctly guess their character wins!</li>
    </ul>
  </div>
  <div class="divider"></div>
  <button class="btn btn-dark" onclick="startGame()">New Game</button>
  <button class="btn btn-ghost" onclick="showScreen('welcome')">Change players</button>
</div>

<script>
const people = [
  // Historical tyrants & rulers
  "King Henry VIII", "Vlad the Impaler", "Nero", "Caligula",
  "Ivan the Terrible", "Attila the Hun", "Genghis Khan", "Robespierre",
  "Torquemada", "King Leopold II", "Napoleon Bonaparte", "Marie Antoinette",
  "Rasputin", "Cleopatra",
  // 20th century dictators
  "Adolf Hitler", "Joseph Stalin", "Mao Zedong", "Benito Mussolini",
  "Pol Pot", "Idi Amin", "Saddam Hussein", "Kim Jong-il",
  "Muammar Gaddafi", "Francisco Franco", "Robert Mugabe", "Augusto Pinochet",
  "Nicolae Ceaușescu", "Kim Jong-un",
  // Controversial politicians
  "Donald Trump", "Vladimir Putin", "Fidel Castro", "Che Guevara",
  "Bill Clinton", "Richard Nixon", "Joe McCarthy", "Boris Johnson",
  "Silvio Berlusconi", "Slobodan Milošević",
  // Sexual predators & abusers
  "Jeffrey Epstein", "Harvey Weinstein", "Bill Cosby", "R. Kelly",
  "Jimmy Savile", "Jared Fogle", "Keith Raniere", "Larry Nassar",
  "Ghislaine Maxwell",
  // Serial killers
  "Ted Bundy", "Jeffrey Dahmer", "Charles Manson", "John Wayne Gacy",
  "Jack the Ripper", "BTK Killer", "Aileen Wuornos", "Harold Shipman",
  "Ed Gein", "Fred West", "Richard Ramirez", "Andrei Chikatilo",
  "Joseph Kony",
  // Crime bosses & terrorists
  "Al Capone", "Pablo Escobar", "El Chapo", "John Gotti",
  "Osama bin Laden", "Abu Bakr al-Baghdadi",
  // Celebrity controversies
  "O.J. Simpson", "Michael Jackson", "Kanye West", "Chris Brown",
  "Mike Tyson", "Lance Armstrong", "Marilyn Manson", "Aaron Hernandez",
  // Fraudsters & con artists
  "Bernie Madoff", "Elizabeth Holmes", "Sam Bankman-Fried", "Martin Shkreli",
  "Charles Ponzi",
  // Cult leaders
  "Jim Jones", "David Koresh",
  // Polarising figures
  "Julian Assange", "Edward Snowden", "Mark Zuckerberg", "Elon Musk",
];

let numPlayers = 2;
let characters = [];  // characters[i] is assigned to Player i+1
let step = 0;         // which player is currently on the reveal screen (0-indexed)

function setPlayers(n) {
  numPlayers = n;
  document.querySelectorAll('.count-btn').forEach((b, i) => {
    b.classList.toggle('active', i + 2 === n);
  });
}

function startGame() {
  const shuffled = [...people].sort(() => Math.random() - 0.5);
  characters = shuffled.slice(0, numPlayers);
  step = 0;
  showReveal();
}

function showReveal() {
  // Player (step+1) sees characters[(step+1) % numPlayers]
  const playerNum = step + 1;
  const seesIdx   = (step + 1) % numPlayers;
  const seesName  = characters[seesIdx];
  const isLast    = step === numPlayers - 1;

  document.getElementById('reveal-badge').textContent = `Player ${playerNum} of ${numPlayers}`;
  document.getElementById('reveal-name').textContent  = seesName;
  document.getElementById('reveal-btn').textContent   = isLast
    ? "Let's Play!"
    : `Got it — pass to Player ${playerNum + 1} →`;

  fetchWikiImage(seesName, document.getElementById('reveal-img'));
  showScreen('reveal');
}

function goHandover() {
  if (step === numPlayers - 1) { showScreen('playing'); return; }
  const next = step + 2;
  document.getElementById('handover-title').textContent = `Hand to Player ${next}`;
  document.getElementById('handover-btn').textContent   = `I'm Player ${next} — Show my character`;
  showScreen('handover');
}

function goNextReveal() {
  step++;
  showReveal();
}

function reroll() {
  const seesIdx = (step + 1) % numPlayers;
  const pool = people.filter(p => !characters.includes(p));
  if (!pool.length) return;
  characters[seesIdx] = pool[Math.floor(Math.random() * pool.length)];
  document.getElementById('reveal-name').textContent = characters[seesIdx];
  fetchWikiImage(characters[seesIdx], document.getElementById('reveal-img'));
}

async function fetchWikiImage(name, imgEl) {
  imgEl.classList.add('hidden');
  const url = `https://en.wikipedia.org/w/api.php?action=query&titles=${encodeURIComponent(name)}&prop=pageimages&format=json&pithumbsize=400&origin=*`;
  try {
    const data = await fetch(url).then(r => r.json());
    const page = Object.values(data.query.pages)[0];
    if (page.thumbnail) {
      imgEl.src = page.thumbnail.source;
      imgEl.classList.remove('hidden');
    }
  } catch(e) {}
}

function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
}
</script>
</body>
</html>"""

PORT = 1337

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(HTML.encode('utf-8'))

    def log_message(self, format, *args):
        pass  # suppress request logs

if __name__ == '__main__':
    with socketserver.TCPServer(('', PORT), Handler) as httpd:
        httpd.allow_reuse_address = True
        print(f'Game running → http://localhost:{PORT}')
        httpd.serve_forever()
