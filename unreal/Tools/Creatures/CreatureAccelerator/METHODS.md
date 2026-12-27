# Creature production decision record

## What to keep and what to change

The benchmark is the approved second sheet. The team reported a bark-like crown,
uniform ribs, unconvincing hands and face and poor separation of exposed tissue,
skin, bone and garments. These are reported defects. No four-way matched render
set or approved second sheet was available for a new visual verdict.

* In HollowProductionR2/hollow_bone.py the limb construction uses paths,
  tapered sections and noise. hollow3_bone.py likewise builds crags along
  paths. Changing noise cannot establish a convincing skull insertion or
  cortical plane. In hollow3_body.py the rib displacement repeats on a
  roughly 0.0315-unit band. Local noise leaves the periodic anatomy in place.
  Replace these inputs with a reviewed high sculpt and deformation mesh.
* Keep a pristine copy of the licensed source base and skeleton. Reuse drape
  simulation for cloth studies after panel cuts are blocked. Preserve the
  ordered material slots, custom mask meanings and native motion names from
  hollow3_game.py. Inspect weight transfers at fingers, underarms, mouth,
  attachment seams and narrow gaps. Nearby surfaces need not share a bone.
* Use STUDIO.md to review silhouette and sculpt. Use stage.py for high-to-low
  projection and checked export. Preserve weighted gameplay topology at face
  and joints. Repair loops by hand before trusting a decimated LOD. Reuse
  common master materials and instances across parts only where channel
  conventions agree. Bake broad tissue response separately from microdetail.
  Do not paint shadows into the color texture.

## Technology shortlist

The comparisons below are capability and resource checks. No vendor received
project inputs. No subscriptions, cloud jobs or external model runs occurred.
No generated mesh was measured against this concept. Commercial prices vary by
plan and region. Recheck costs, input permissions, retention, checkpoint,
dependency and distribution licenses before any trial.

| Route | Decision and cost boundary |
| --- | --- |
| [MakeHuman](https://static.makehumancommunity.org/makehuman/faq/can_i_sell_models_created_with_makehuman.html) + [Blender Multires](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/multiresolution.html) | Preferred local route. No new seat cost. Standard exported base is CC0. Verify add-ons, garments, scans and acquired textures individually. Keep a pristine rig. Split the sculpt by region to fit 16 GB RAM. |
| [QuadriFlow](https://docs.blender.org/manual/en/5.4/modeling/meshes/retopology.html) + [Cycles](https://docs.blender.org/manual/en/latest/render/cycles/baking.html) | Included tools. Use remeshing only to explore clean surface flow. Rebuild expressive loops manually. CPU baking avoids competition for the 6 GB GPU. Linked documentation describes principles. Actual tests used Blender 4.3.2. |
| [ZBrush](https://support.maxon.net/hc/en-us/articles/4716058124444-How-do-I-subscribe-to-ZBrush) + [Substance 3D Painter](https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/how-to-bake-mesh-maps) | Optional paid seats if already available to the artist. Useful for detailed sculpt layers, cage inspection, masks and channel finishing. Return the authored pair to Blender. Keep naming and texture rights traceable. |
| [TripoSR](https://github.com/VAST-AI-Research/TripoSR) | MIT project, about 6 GB default for one image. Little local headroom. Consider an isolated public-domain proxy test only. Unseen anatomy, underside, claw separation and deformation remain unresolved by a single view. |
| [Meshy multi-image API](https://docs.meshy.ai/en/api/v2/multi-image-to-3d) | One to four images of the same object. [Private output requires a paid plan](https://help.meshy.ai/en/articles/10137554-what-is-the-ownership-of-the-generated-models) and [API costs consume credits](https://docs.meshy.ai/en/api/pricing). Require explicit approval before transmitting art. Use aligned orthogonal crops and reserve three-quarter for independent evaluation. |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | PBR-capable generation with a 24 GB minimum GPU. Remote hardware or a separate workstation would incur cost. Review bundled component terms independently. |
| [Hunyuan3D 2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | 10 GB geometry, 21 GB texture and 29 GB combined. [Section 5(c)](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE) restricts outputs by territory. Exclude from worldwide production pending explicit clearance. |
| [UniRig](https://github.com/VAST-AI-Research/UniRig) / [Mixamo](https://helpx.adobe.com/si/creative-cloud/faq/mixamo-faq.html) | UniRig generation calls for at least 8 GB GPU memory. Mixamo auto-rig targets humanoid bipeds and involves upload. Neither has project evidence for fused or asymmetric rigs. Retain native actions for compatible skeletons. Author separate rest poses and chain maps for new families. |

For future comparisons use a cleared proxy. Keep every route on the same pose,
lighting, scale and camera. Withhold one view from reconstruction. Record artist
repair hours, joint and landmark drift, UV and bake defects, deformation failures,
material readability at play distance, per-LOD cost and licensing burden. Reject
a candidate if visible improvement disappears at gameplay size or repairing its
rig costs more than working from the existing anatomical base.

## Local verification before any promotion

1. Inspect each part and LOD against the full-resolution posed source. Check
   flipped faces, thin geometry, material slot order, tangent green orientation,
   border dilation, cage bleed and scale. Compare role-specific packed channels.
2. Stage into a new scratch location. Use the [UE 5.9 skeletal FBX workflow](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-skeletal-mesh-pipeline-in-unreal-engine?application_version=5.9).
   The Blender round trip used FBX 7400. Epic documents an FBX 2020.2 pipeline.
   Verify importer compatibility locally, units, root, bone list, bounds,
   material overrides and LOD skinning. Decline any change to production
   skeletons or shared physics assets. Check source animation orientation and
   pose at contact. For incompatible hierarchies use a reviewed [custom rig](https://dev.epicgames.com/documentation/unreal-engine/retarget-manager-in-unreal-engine?application_version=5.9).
3. Test matched native 1080p captures on i7-4770, GTX 1660 Ti 6 GB and 16 GB RAM.
   Repeat a warmed route with one, several and peak visible creatures, identical
   lighting and effects. Log frame, game thread, render and GPU times, hitches,
   animation updates, draw calls and resident memory. Use [STAT STREAMING](https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-metrics-in-unreal-engine?application_version=5.9)
   to inspect pool pressure. Compare frames exceeding 16.67 ms and p95/p99,
   especially during attacks, transitions and streaming. Check native-camera
   readability and pop at LOD switches. Prefer streamable mip chains, padded
   atlases where shared, and bone evaluation reduction only for reviewed
   cosmetic chains. Preserve event and combat updates at all distances.
4. Record visual approval and performance evidence separately. Reject any
   regression in timing, accessibility, frame pacing, animation or art direction.
   Roll back by dropping the isolated candidate selection and scratch build.
