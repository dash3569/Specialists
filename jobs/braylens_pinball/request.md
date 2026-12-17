Make "Braylen's North Pole Pinball", a Christmas present for Braylen, who is 7. One Python file using tkinter. It must look special: rich, cheerful, polished cartoon graphics.

Use only the original characters described here. Do not use characters, names, badges, places or music from any TV show, film or other game.

THE STORY
Six puppies live at the North Pole and help Santa get ready for Christmas Eve. All six are equally important.

TABLE
- Window 620x900, fixed size. The whole table is visible; nothing scrolls.
- Background: a snowy North Pole village at night. Dark blue to violet gradient sky, stars, green northern lights, snowy hills, small cottages with glowing windows, a big decorated Christmas tree in the middle. Draw it once at the start.
- A few snowflakes fall slowly behind the pups.
- Candy cane striped side walls, a rounded top, and a launch lane on the right.
- Six round pup bumpers, radius about 38, in two staggered rows of three in the upper half, with gaps at least 50 pixels wide between them:
  - Biscuit the baker: cream fur, floppy ears, tall white baker hat with a red band.
  - Jingle the bell ringer: brown fur, pointed ears, purple collar with a big gold bell.
  - Tinker the toymaker: grey fur, one ear up and one down, round brass glasses.
  - Comet the stargazer: black fur with a white star on the forehead, silver scarf.
  - Maple the sled puller: russet fur, white cheeks, teal knitted hat with a pompom.
  - Button the gift wrapper: white fur with brown patches, a big striped ribbon bow on one ear.
- Each pup is a big friendly face: head, ears, muzzle, nose, smile, large eyes with white shines, a dark outline, its own accessory, and a ring of small lights around it. The name is underneath.
- When hit, a pup grows slightly for a moment, its lights flash, and stars pop out.
- The ball is a shiny silver sleigh bell with a highlight and a soft dark shadow, radius 10.
- Two red and white flippers at the bottom with a drain between them.

SCREENS
- Title: the game name, all six pups, "Merry Christmas, Braylen!", "Love, Pappy" below it, and "Press SPACE to play".
- During play: score, high score and balls left, always visible.
- Messages: "PRESS SPACE TO LAUNCH", "GREAT JOB, BRAYLEN!", "BALL LOST", "GAME OVER".

CONTROLS
- Space: start the game, and launch the ball with one press.
- Left and Right arrows: hold to raise the left or right flipper.
- P: pause. M: mute. H: reset the high score, only on the game over screen.

RULES
- 3 balls. Each drain costs exactly one ball.
- Friendly start: if a ball drains within 10 seconds of launch, return it to the launch lane free, once per ball.
- Each pup hit gives 100 points and leaves that pup's lights on.
- When all six pups are lit: 5000 bonus points, "GREAT JOB, BRAYLEN!", a short fireworks display, then the pup lights go off and can be collected again.
- After the last ball show GAME OVER, the score and the high score. Space starts a new game.
- Save the high score so it survives closing the game.

BALL PHYSICS
- Gentle gravity and a fairly slow ball, easy for a 7 year old to follow.
- Set a maximum speed. Each frame, move the ball in several small steps, each shorter than the ball's radius, checking collisions at every step, so it cannot pass through walls, pups or flippers.
- Treat each flipper as a thick line from its pivot to its tip. Find the nearest point on it, push the ball out, and reflect the ball's speed. A flipper that is moving up also adds upward speed. A resting flipper lets the ball roll.
- Sloping guides lead the ball from the side walls to the flippers.
- The ball can only leave the table through the drain.
- If the ball barely moves for 3 seconds outside the launch lane, nudge it.

SOUND
- Cheerful original sounds for launch, flippers, each pup (six different notes), the bonus and a lost ball.
- Short, gentle, original winter music. Do not copy an existing song.

Do not add ramps, multiball, extra tables or missions.
