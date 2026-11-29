/* The Sports Page: rivalries and what the winner takes home. Shared by watch.html and
   game.html so the two pages can never disagree. Hand-kept: every name is a long-standing
   trophy or series name; add one only with a source. Matched on any of ESPN's names for a
   team (location, short name), in either order. */
(function(){
var RIV = [
  ['Michigan','Ohio State','The Game'], ['Alabama','Auburn','the Iron Bowl'],
  ['USC','UCLA','the Victory Bell'], ['Duke','North Carolina','the Victory Bell'],
  ['Georgia','Georgia Tech','Clean, Old-Fashioned Hate'], ['Clemson','South Carolina','the Palmetto Bowl'],
  ['Ole Miss','Mississippi State','the Egg Bowl'], ['Minnesota','Wisconsin',"Paul Bunyan's Axe"],
  ['Iowa','Nebraska','the Heroes Trophy'], ['Iowa','Minnesota','Floyd of Rosedale'],
  ['Iowa','Iowa State','the Cy-Hawk Trophy'], ['Indiana','Purdue','the Old Oaken Bucket'],
  ['Arizona','Arizona State','the Territorial Cup'], ['Virginia','Virginia Tech','the Commonwealth Cup'],
  ['Kentucky','Louisville',"the Governor's Cup"], ['Washington','Washington State','the Apple Cup'],
  ['Notre Dame','USC','the Jeweled Shillelagh'], ['Notre Dame','Stanford','the Legends Trophy'],
  ['Michigan','Michigan State','the Paul Bunyan Trophy'], ['Penn State','Michigan State','the Land Grant Trophy'],
  ['California','Stanford','the Big Game and the Stanford Axe'], ['BYU','Utah','the Holy War'],
  ['Pittsburgh','West Virginia','the Backyard Brawl'], ['Florida','Florida State','the in-state title'],
  ['Texas','Texas A&M','the Lone Star Showdown'], ['Army','Navy',"Army-Navy and the Commander-in-Chief's Trophy"],
  ['Kansas','Kansas State','the Sunflower Showdown'], ['Colorado','Colorado State','the Rocky Mountain Showdown']
];
window.tspRivalry = function(namesA, namesB){
  function has(ns, n){ return ns.indexOf(n) >= 0; }
  for(var i=0;i<RIV.length;i++){ var r = RIV[i];
    if((has(namesA,r[0]) && has(namesB,r[1])) || (has(namesA,r[1]) && has(namesB,r[0]))) return r[2]; }
  return null;
};
})();
