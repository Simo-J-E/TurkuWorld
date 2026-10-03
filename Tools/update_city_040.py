"""Apply the 0.4 city details to the delivered scene without rebuilding the base map.
Run with Tools/requirements.txt installed. All output is already saved in the ZIP.
Manual changes to this update's scene subtree stop regeneration; assets use .regenerated.
"""
from citykit import Patch
from tree_clearance_040 import clear_skating_trees
from street_geometry_040 import Streets
from landmark_geometry_040 import boats,kupittaa
from shopfront_geometry_040 import storefronts,ambience

def main():
 print("Loading saved scene",flush=True);p=Patch();print("Constructing road masks",flush=True);s=Streets(p);print("Saving updated road geometry",flush=True);s.build();boats(p);kupittaa(p);storefronts(p,s);ambience(p,s);clear_skating_trees(p);p.save()
 print('Saved complete 0.4.0 scene and editable source records.')
if __name__=='__main__':main()
