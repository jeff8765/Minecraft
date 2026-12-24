// MADE BY tools/make_park.py from tools/park/things/winter_ice.py - change it there, not here.
export const IDS = {"penguin":"park:rink_penguin","skate":"park:giant_skate","lights":"park:disco_lights","rod":"park:ice_rod","catch":"park:ice_catch","seat":"park:ice_seat","ice":"park:rink_ice","hole":"park:ice_hole","stool":"park:fish_stool","trophy":"park:golden_fish"};
export const FX = {"puff":"park:ice_puff","drops":"park:ice_drops","twinkle":"park:ice_twinkle","confetti":"park:confetti"};
export const TAPPED = "park:ice_tapped";
export const SOUNDS = {"cast":["random.pop",0.7,0.6],"plop":["random.splash",1.5,0.35],"bite":["note.bell",1.5,1.0],"land":["random.pop",1.3,0.9],"new":["random.levelup",1.4,0.7],"got":["random.orb",1.0,0.7],"miss":["note.flute",0.7,0.5],"early":["random.pop",1.7,0.5],"all":["random.levelup",0.8,1.0],"clap":["random.pop",1.6,0.4],"on":["random.pop",1.0,0.8],"bump":["mob.slime.small",1.4,0.7],"wall":["step.snow",0.8,0.6],"whee":["note.flute",1.6,0.6],"star":["note.bell",1.0,0.8],"horn":["note.flute",1.0,0.9],"cheer":["random.levelup",1.1,0.8],"swap":["random.pop",1.5,0.6],"tune":["note.pling",0.75,0.45],"bass":["note.bass",0.75,0.5],"kick":["note.bd",0.9,0.4],"hat":["note.hat",1.2,0.15]};
export const SAYS = {
 "names": [
  "an old boot",
  "one of Mittens' mittens",
  "a rubber duck",
  "a very small shark in a hat",
  "a sleepy fish",
  "one of Socks' socks",
  "an alarm clock",
  "a cold pizza",
  "a penguin in the bath",
  "THE KING FISH"
 ],
 "short": [
  "Boot",
  "Mitten",
  "Duck",
  "Tiny shark",
  "Sleepy fish",
  "Stripy sock",
  "Alarm clock",
  "Cold pizza",
  "Bathing penguin",
  "King Fish"
 ],
 "what": [
  "Somebody has a wet foot.",
  "It is as big as you are!",
  "Quack!",
  "How do you do?",
  "Shhh. Five more minutes...",
  "Phew! Put it back!",
  "RRRING! Good morning, fish!",
  "Extra cold, please.",
  "Do you MIND? I'm in the bath!",
  "He bows to you."
 ],
 "tap": "\u00a7eTap to fish!",
 "pull": "\u00a7c\u00a7lPULL!",
 "pull_small": "Tap the float!",
 "cast": "\u00a7bPlop!\u00a7r Wait until the float dips... then tap!",
 "wait": "\u00a77Not yet... wait for the dip!",
 "sat": "\u00a7bComfy!\u00a7r Watch the float. When it dips, tap it! \u00a77(sneak to get up)",
 "miss": [
  "\u00a7eIt wriggled off!\u00a7r Here comes another one...",
  "\u00a7eSo close!\u00a7r The next one is hungrier.",
  "\u00a7eOops!\u00a7r The penguin tells the fish to hold on tighter."
 ],
 "new": "\u00a7a\u00a7lNEW!\u00a7r \u00a7f{n} of {all} found",
 "again": "\u00a77{n} of {all} found",
 "king_next": "\u00a76\u00a7lSomething BIG and golden is down there now...",
 "all": "\u00a76\u00a7lYOU FOUND THEM ALL!",
 "all_small": "The golden fish is yours to keep",
 "prize": "\u00a76The penguins give you a golden fish!\u00a7r Put it wherever you like. The valley gets ",
 "busy": "\u00a77Somebody is fishing here. Try another hole!",
 "bye": "\u00a77You pack up your rod.",
 "captain": "\u00a7bCaptain Fishbeard:\u00a7r ",
 "captain_none": "Nothing yet? Tap a hole and wait for the dip!",
 "captain_some": "You have found {n} of {all}: {list}. Still down there: {rest} more!",
 "captain_king": "Only the King Fish is left. Go and get him!",
 "captain_all": "You have found EVERYTHING! Even my old boot.",
 "captain_says": [
  "Arrr! I mean... quack.",
  "Fish like jokes. Tell them one.",
  "I once caught a fish THIS big!",
  "Shhh. They can hear us."
 ],
 "guest_cast": [
  "Here, fishy fishy!",
  "Do fish like cocoa?",
  "My bottom is cold!",
  "Shhh..."
 ],
 "guest_got": [
  "A BOOT?!",
  "Whose mitten is THAT?",
  "Quack quack!",
  "It has a HAT on!",
  "Aww, he's asleep.",
  "Pooh! A sock!",
  "RRRING!",
  "Yum, cold pizza!",
  "Oh! Excuse me, sir!",
  "Your Majesty!"
 ],
 "guest_moved": [
  "You have a go!",
  "I've saved you a warm seat!"
 ],
 "cheers": [
  "Well done!",
  "Flap flap!",
  "Bravo!",
  "Yum!"
 ],
 "look": [
  "It's dipping!",
  "PULL!",
  "NOW!"
 ],
 "trophy": "\u00a76The King Fish!\u00a7r You found every single thing in the pond.",
 "on": "\u00a7bYou're skating!\u00a7r It glides where you look. \u00a77(sneak to get off)",
 "off": "\u00a77Tap the ice to skate again.",
 "full": "\u00a77All the skates are out. Wait for one to come back!",
 "drive": "\u00a77Look where you want to go. Look down to stop.",
 "bump": [
  "Wheeee!",
  "Again! Again!",
  "I'm a spinning top!",
  "Hee hee!",
  "Boing!",
  "Pardon my flippers!"
 ],
 "bump_guest": [
  "Oops! Hee hee!",
  "Bumpity!",
  "Beep beep!",
  "Watch my toes!"
 ],
 "oops": [
  "Oof! My bottom!",
  "I meant to do that.",
  "The ice is slippy!"
 ],
 "skating": [
  "Wheeee!",
  "Look, one leg!",
  "I can't stop!",
  "La la la!",
  "Disco penguins!"
 ],
 "conga": "\u00a7d\u00a7lFOLLOW THE PENGUIN!",
 "conga_small": "The one with the crown and the star glasses",
 "conga_bar": "\u00a7dFollow the penguin!\u00a7r ",
 "conga_near": "\u00a7aRight behind!\u00a7r ",
 "conga_guests": [
  "Conga!",
  "Follow that penguin!",
  "Left foot, right foot!"
 ],
 "done": [
  "\u00a7a\u00a7lWHAT A DANCE!",
  "\u00a7a\u00a7lLOVELY WADDLING!",
  "\u00a76\u00a7lPENGUIN CHAMPION!"
 ],
 "done_small": "The penguins clap for you",
 "lead": [
  "Follow meeee!",
  "Waddle, waddle, HOP!",
  "Conga time!"
 ],
 "cheer": [
  "Hooray!",
  "Flap flap!",
  "Yippee!",
  "Bravo!"
 ],
 "dj": "\u00a7dDJ Flippers plays:\u00a7r "
};
export const POND = {"holes":[[3.5,3.5],[3.5,6.5],[3.5,9.5],[11.5,3.5],[11.5,6.5],[11.5,9.5]],"stools":[[5.5,3.5],[5.5,6.5],[5.5,9.5],[9.5,3.5],[9.5,6.5],[9.5,9.5]],"bench":0.5,"aisle":7.5,"gate":[7.5,1,1.0],"lanes":[2.15,12.85],"captain":[7.5,1,10.3],"kinds":10,"NEW":0.75,"SURE":3,"WAIT":[50,100],"FIRST":[30,60],"DIP":50,"HELP":20,"LATE":8,"SHOW":60,"FAR":6.5,"GUEST_WAIT":[60,130],"GUEST_DIP":22,"GUEST_GOES":[1,2],"PRIZE":25,"KEY":"park:icefish"};
export const RINK = {"mid":[10.5,9.0],"ice":[1.0,20.0,2.0,16.0],"R":0.72,"edge":0.8,"island":2.2,"racks":[[2.3,3.0],[4.3,3.0],[16.7,3.0],[18.7,3.0]],"bench":0.46,"SPEED":3.8,"FAST":5.4,"SLOW":1.2,"GRIP":0.065,"BRAKE":50,"BOUNCE":0.5,"inner":[3.9,3.4],"outer":[8.3,5.7],"penguins":[{"kind":0,"lane":0.15,"speed":2.0,"a":40},{"kind":1,"lane":0.55,"speed":2.5,"a":110},{"kind":2,"lane":0.85,"speed":2.8,"a":190},{"kind":3,"lane":0.35,"speed":2.2,"a":250},{"kind":4,"lane":0.95,"speed":2.6,"a":320}],"leader":{"kind":5,"lane":0.5,"speed":2.4,"a":0},"dj":[10.5,2,9.6],"GUEST":[2.0,2.9],"in":[[11.4,1,0.5],[11.4,1,2.6]],"out":[[9.6,1,2.6],[9.6,1,0.5]],"leave_at":-101,"OOPS":0.0016,"BUMP":0.42,"TWIRL":26,"FIRST":260,"EVERY":[560,900],"QUIET":1500,"CONGA":340,"GAP":1.25,"WIGGLE":0.36,"LOBES":3,"PACE":2.5,"NEAR":3.4,"STARS":5,"STAR":44,"PULL":0.55,"CHEER":70,"BEAT":5};
export const TUNES = [[0,null,4,7,null,7,9,7,4,null,0,2,4,null,null,null,0,null,4,7,null,7,12,9,7,null,4,2,0,null,null,null],[7,7,null,9,7,null,4,null,5,5,null,7,5,null,2,null,4,4,null,5,4,null,0,null,2,4,5,7,null,11,12,null],[0,0,3,null,5,5,3,null,0,0,3,5,7,null,null,null,10,null,7,null,5,null,3,null,5,3,0,null,0,null,null,null]];
export const BASS = [[0,0,5,7],[0,5,0,7],[0,0,5,0]];
export const TUNE_NAMES = ["Waddle Waddle","Hop on One Flipper","The Sneaky Slide"];
