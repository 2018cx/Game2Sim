import collections,hashlib,itertools,json,math,sys
from pathlib import Path
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);sys.path.insert(0,str(root));from env.factory import Factory
names=('coal','ore0','ore1','ship0','ship1','ship2','ship3','ore5')
starts={}
for seed in range(41,57):
 w=Factory(seed)
 try:
  pads={tag:list(w.call('getBasePositionAndOrientation',w.pads[tag])[0]) for tag in names}
  for tag,v in pads.items():assert math.dist(v[:2],w.xy[tag])<.0001,(tag,v,w.xy[tag])
  start={'actual_named_fixture_base_positions_m':pads,'actual_native_supply_bodies':{v['origin']:list(w.pos(k)) for k,v in w.items.items()},'actual_target_rules':w.start['shipment_targets']}
  starts[str(seed)]=start
 finally:w.close()
pairs={}
for a,b in itertools.combinations(starts,2):
 x=starts[a]['actual_named_fixture_base_positions_m'];y=starts[b]['actual_named_fixture_base_positions_m'];d={k:math.dist(x[k],y[k]) for k in names}
 pairs[f'{a}/{b}']={'macro_fixture_changes':sum(v>.10 for v in d.values()),'max_displacement_m':max(d.values()),'mean_displacement_m':sum(d.values())/len(d)}
assert len(starts)==16 and len(pairs)==120 and min(p['macro_fixture_changes'] for p in pairs.values())>=1
dest.write_text(json.dumps({'model':root.name,'actual_starts':starts,'pairwise_actual_layout_differences':pairs,'minimum_macro_fixture_changes_over_all_pairs':min(v['macro_fixture_changes'] for v in pairs.values()),'maximum_native_fixture_displacement_m':max(p['max_displacement_m'] for p in pairs.values()),'minimum_pairwise_max_displacement_m':min(p['max_displacement_m'] for p in pairs.values())},indent=2)+'\n')
print(root.name,'16 physically instantiated layouts; 120 pairwise native comparisons; at least',min(v['macro_fixture_changes'] for v in pairs.values()),'named fixtures shifted >0.10 m each pair')
