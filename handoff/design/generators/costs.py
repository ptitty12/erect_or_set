import json
P='/mnt/user-data/outputs/artifacts/2e1f299c-2ce7-4de0-a927-646c03b5103f/project/'
bar=lambda L:f"({L} / 1 inch * 0.48 + 3)"
t={"title":"What it costs","about":"Price the whole wall and desk, or just the first part","show":"model","format":"4.161","suggested":True,
 "headline":"About ${total:0}","note":"Prices seen December 29, 2026, before sales tax and freight. Shelf bends, desk arms, feet, wall screws and the TV mount are guesses.",
 "look":[0.5,-1,0.5],
 "let":{
  "posts":f"3 * {bar('over_desk.tall')} + 3 * {bar('media.tall')} + {bar('media.short')}",
  "panels":"sides * 81","slims":"slim * 60",
  "tops":"if(walnut > 0.5, 218, 141) * 2 + elbow * if(walnut > 0.5, 162, 120)",
  "frames":f"(2 + 2 * elbow) * (2 * {bar('26.5 inch')} + {bar('20 inch')} + 2 * 11.34 + 2 * 6) + elbow * 2 * 11.34 + (5 + 6 * elbow) * 5.25 + 3 * 20",
  "bolts":"(sides + slim) * 4 * 1.07 + ((2 + 2 * elbow) * 8 + 14 * elbow + 11) * 0.87",
  "rest":"30 + 5","tv":"35",
  "total":"posts + panels + slims + tops + frames + bolts + rest + tv"},
 "rows":[
  {"name":"Side panel shelves","slider":"sides","range":[0,8],"start":8,"step":1,"shownAs":"count"},
  {"name":"Slim shelves","slider":"slim","range":[0,8],"start":8,"step":1,"shownAs":"count"},
  {"name":"Walnut tops (0 is birch)","slider":"walnut","range":[0,1],"start":1,"step":1,"shownAs":"count"},
  {"name":"Desk elbow (1 is yes)","slider":"elbow","range":[0,1],"start":1,"step":1,"shownAs":"count"},
  {"name":"Metal shelves","value":"${panels + slims:0}","parts":["panel_shelf","slim_shelf"],"color":"blue","note":"Bare aluminum. About $81 each with side panels and $60 slim, at eight or more. One alone costs about $30 more."},
  {"name":"Wall posts","value":"${posts:0}","parts":["post"],"color":"green","note":"80/20 series 10, smooth front, cut to length."},
  {"name":"Desk tops","value":"${tops:0}","parts":["desk_top"],"color":"orange","note":"Finished engineered wood from Home Depot, in lengths they sell."},
  {"name":"Desk legs and brackets","value":"${frames:0}","parts":["bar","corner_plate","small_bracket","desk_arm","foot"],"color":"purple","note":"Plain bought legs would save about $200."},
  {"name":"Bolts and slot nuts","value":"${bolts:0}","note":"80/20 prices. Other sellers of 10 series parts are cheaper."},
  {"name":"Wall screws and caps","value":"${rest:0}"},
  {"name":"TV mount","value":"${tv:0}","parts":["tv_mount"],"color":"gray"}]}
json.dump(t,open(P+'costs.tab.txt','w'),indent=1)
