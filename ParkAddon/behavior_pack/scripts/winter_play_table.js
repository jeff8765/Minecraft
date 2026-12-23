// MADE BY tools/make_park.py from tools/park/things/winter_play.py - change it there, not here.
export const IDS = {"seat":"park:play_seat","snowman":"park:play_snowman","choice":"park:snow_choice","village":"park:globe_village","flakes":"park:globe_flakes","yeti":"park:yeti_socks","basket":"park:toss_basket","pot":"park:teapot","rings":"park:curl_rings","arrow":"park:curl_arrow","sweeper":"park:sweeper","base":"park:globe_base","button":"park:globe_button"};
export const FX = {"snow":"park:play_snow","puff":"park:play_puff","confetti":"park:confetti","heart":"minecraft:heart_particle"};
export const TAPPED = "park:play_tapped";
export const SOUNDS = {"puff":["dig.snow",0.8,1.0],"pop":["random.pop",1.2,0.8],"swap":["random.pop",1.7,0.6],"wake":["random.levelup",1.3,0.7],"tune":["note.flute",1.0,0.6],"drum":["note.bd",1.0,0.4],"tick":["note.hat",1.0,1.0],"whoosh":["mob.bat.takeoff",0.8,0.9],"clink":["note.bell",1.6,0.8],"bump":["mob.slime.small",1.2,0.7],"sweep":["step.snow",1.4,0.5],"land":["random.pop",0.8,0.8],"bullseye":["random.levelup",1.0,0.8],"cheer":["random.orb",1.2,0.7],"shake":["note.bell",0.8,0.9],"twinkle":["note.bell",1.9,0.25],"yeti":["mob.polarbear_baby.idle",0.6,1.0],"throw":["mob.bat.takeoff",0.6,1.0],"oops":["note.flute",0.6,0.9],"tada":["random.levelup",0.9,0.9]};
export const SAYS = {
 "stage": [
  "\u00a7bOne!\u00a7r A fat snow tummy. Tap again!",
  "\u00a7bTwo!\u00a7r Tap once more for his head!",
  "\u00a7bThree!\u00a7r Now dress him: tap the hat, nose, scarf and arms. Then tap the \u00a7cheart\u00a7r!"
 ],
 "first": "\u00a7bTap the snow heap first!\u00a7r Three balls of snow, and he is ready to dress.",
 "belly": "\u00a77He giggles in his sleep.\u00a7r Tap the big red \u00a7cheart\u00a7r to wake him up!",
 "hats": [
  "top hat",
  "bobble hat",
  "golden crown",
  "teapot hat",
  "flower pot hat"
 ],
 "noses": [
  "carrot nose",
  "banana nose",
  "fish nose",
  "clown nose",
  "pickle nose",
  "ice cream nose"
 ],
 "scarves": [
  "red scarf",
  "green scarf",
  "blue scarf",
  "pink scarf",
  "tiger scarf"
 ],
 "arms": [
  "stick arms",
  "mitten arms",
  "fork and spoon arms",
  "wobbly tentacles",
  "butterfly wings"
 ],
 "awake": "\u00a7a\u00a7lHE'S ALIVE!\u00a7r\u00a7a He says: \u00a7r",
 "choices": [
  "Hat",
  "Nose",
  "Scarf",
  "Arms",
  "Wake him up!"
 ],
 "wake": [
  "Whoa! I have a tummy!",
  "Is it summer yet? ...No? PHEW!",
  "Hello! Who sneezed?",
  "I dreamed I was a puddle!",
  "Ta-daa! It's ME!",
  "Do I smell cocoa? Keep it AWAY from me!"
 ],
 "nose": [
  "Something smells like carrots...",
  "My nose is a-PEEL-ing!",
  "My nose wants to go swimming!",
  "Honk honk! Excuse my nose!",
  "I'm kind of a big dill!",
  "Nobody lick my nose!"
 ],
 "man": [
  "Freeze! Hee hee, get it?",
  "I'm snow happy!",
  "Ice to meet you!",
  "My bottom is freezing. So is my top!",
  "I had a brrr-ito for lunch!",
  "Dance like a snowflake!",
  "I can't feel my feet. Oh, I have none!",
  "Hug me! ...Not too long.",
  "Who turned the sun on?",
  "I'm the coolest!",
  "What do snowmen eat? Ice-bergers!"
 ],
 "bye": "\u00a77The oldest snowman waved goodbye and went to visit the North Pole.",
 "builder": [
  "He needs a bigger tummy!",
  "Is that his head or his bottom?",
  "Don't sneeze, snowman!",
  "He looks like my uncle!",
  "I made a friend!"
 ],
 "sit": "\u00a7bYou are a teapot!\u00a7r Wait for your turn... \u00a77(sneak to get off)",
 "aim": "Look \u00a7eleft or right\u00a7r to aim, \u00a7eup\u00a7r for more push, \u00a7edown\u00a7r for less",
 "count": [
  "\u00a7e3...",
  "\u00a762...",
  "\u00a7c1..."
 ],
 "go": "\u00a7b\u00a7lWHOOOOSH!",
 "score": [
  "\u00a76\u00a7lBULLSEYE!",
  "\u00a7a\u00a7lSo close!",
  "\u00a7bGood slide!",
  "\u00a7eOn the edge!",
  "\u00a7fA lovely ride!"
 ],
 "score_small": [
  "You are the best teapot in the world!",
  "One more little push!",
  "The penguins clap.",
  "A toe in the ring!",
  "The tea is still warm."
 ],
 "bump": [
  "Pardon me!",
  "Clink!",
  "More tea?",
  "Bumpity!",
  "Hee hee!",
  "I'm spilling!"
 ],
 "slide": [
  "I'm a little teapot!",
  "Sweep, penguins, sweep!",
  "Wheeee!",
  "Faster!",
  "Mind the tea!"
 ],
 "busy": "\u00a77This teapot is on its way. Wait for it to come back!",
 "shake": [
  "\u00a7bShake...\u00a7r Again!",
  "\u00a7bShake, shake!\u00a7r One more!",
  "\u00a7b\u00a7lSNOWSTORM!"
 ],
 "float": "\u00a7bYou float!\u00a7r Look at all those snowflakes. \u00a77(sneak to come down)",
 "floating": [
  "I'm a snowflake!",
  "Wheee!",
  "Which way is up?",
  "My hat! Come back!",
  "Hello up there!",
  "Tickly snow!",
  "I'm flying!"
 ],
 "onb": "\u00a7bAll aboard!\u00a7r Socks is warming up his arms... \u00a77(sneak to get off)",
 "look": "\u00a7eLook UP for a higher throw\u00a7r, \u00a7bdown for a gentle one",
 "threw": [
  "\u00a7bA gentle one!",
  "\u00a7aUp you go!",
  "\u00a76\u00a7lSOOO HIGH!"
 ],
 "oops": "\u00a7c\u00a7lOOPS!\u00a7r\u00a77 He missed...?",
 "tada": "\u00a7a\u00a7lTA-DAA!\u00a7r Behind his back!",
 "bye_toss": "\u00a7aThank you, Socks!\u00a7r Tap the basket to fly again.",
 "yeti": [
  "Up you go!",
  "Hup!",
  "Wheee!"
 ],
 "yeti_oops": "Oh dear. Where did they go?",
 "yeti_tada": "TA-DAA! Got you!",
 "yeti_idle": [
  "Who wants to fly?",
  "Socks catch! Socks good at catch!",
  "My socks are itchy."
 ],
 "fly": [
  "AGAIN!",
  "My tummy is still up there!",
  "I can see my house!",
  "WAAAAH!",
  "Don't drop us!",
  "Hello, birds!"
 ],
 "busy_toss": "\u00a77The basket is flying. Wait for it to come down!"
};
export const YARD = {"work":[7.5,1,6.4],"choices":[[5.3,1,5.4],[6.1,1,4.3],[8.9,1,4.3],[9.7,1,5.4],[7.5,1,3.7]],"men":[[2.4,1,8.8],[4.4,1,9.9],[6.5,1,10.4],[8.6,1,10.4],[10.7,1,9.9],[12.7,1,8.8]],"guests":[{"man":[2.2,1,3.0],"stand":[3.7,1,3.0]},{"man":[2.2,1,6.0],"stand":[3.7,1,6.0]},{"man":[12.8,1,3.0],"stand":[11.3,1,3.0]},{"man":[12.8,1,6.0],"stand":[11.3,1,6.0]}],"gate":[7.5,1,1.6],"aisle":1.6,"SMALL":0.62,"most":[5,6,5,5],"BUILD":[26,44],"DANCE":200,"HOP":70,"TALK":70,"DANCES":3};
export const CURL = {"R":0.86,"bench":0.4,"pots":5,"rack":[[2.0,3.0],[2.0,5.0],[2.0,7.0],[3.95,4.0],[3.95,6.0]],"hack":[6.3,5.0],"goal":[23.5,5.0],"box":[5.0,29.0,2.0,8.0],"rings":[0.55,1.15,1.8,2.6],"SLOW":1.25,"BOUNCE":0.8,"WALL":0.6,"FAR":[8.0,26.5],"EVEN":7,"PITCH":[30,5,-20],"TURN":14,"AIM":110,"AIM_GUEST":46,"NEXT":34,"END":50,"WAIT":60,"HOLD":200,"GO":3.2,"BACK":7.0,"queue":[[6.5,1,0.6],[7.9,1,0.6],[9.3,1,0.6],[10.7,1,0.6],[12.1,1,0.6],[13.5,1,0.6]],"front":1.3,"sweepers":[[8.6,2.9],[8.6,7.1]]};
export const GLOBE = {"mid":[6.5,3,6.5],"ring":3.1,"way":[[6.5,1.5,0.5],[6.5,2.5,1.5],[6.5,3,2.5],[6.5,3,3.4]],"UP":[2.2,4.0,5.8],"RISE":0.06,"SINK":0.05,"LAST":[130,90],"SPIN":1.5,"AUTO":170,"INSIDE":4.3,"seats":4};
export const TOSS = {"at":[7.5,1.0,9.0],"shoulder":7.2,"arm":4.4,"hang":1.37,"seats":[[0.658,0.35,0.38,-60.0],[0.0,0.35,0.76,-0.0],[-0.658,0.35,0.38,60.0],[-0.658,0.35,-0.38,120.0],[-0.0,0.35,-0.76,180.0],[0.658,0.35,-0.38,-120.0]],"SIT":3.0,"DIP":1.0,"LOW":50,"HIGH":80,"G":0.0225,"UP":[11.0,16.0,23.0],"OVER":[17.0,19.0,23.0],"BACK":17.5,"LIFT":34,"SWING":8,"CATCH":11,"PAUSE":16,"LAUGH":46,"DOWN":44,"WAIT":60,"HOLD":160,"platform":[7.5,1,1.6],"queue":[[7.5,1,1.5],[6.0,1,1.5],[9.0,1,1.5],[4.5,1,1.2],[10.5,1,1.2]],"hop":[7.5,1,3.3]};
