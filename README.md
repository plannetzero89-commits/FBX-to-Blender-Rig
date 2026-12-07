# FBX to Blender Rig

**Transfer FBX animations to your existing Blender rig without breaking your XYZ Euler animation workflow.**

![Blender](https://img.shields.io/badge/Blender-4.5-orange)
![Version](https://img.shields.io/badge/version-0.2.0-blue)

Developed by **PlanetTzero**.

## About

FBX to Blender Rig is a lightweight Blender add-on designed to transfer animations from imported FBX armatures to compatible existing Blender armatures.

FBX animations often use quaternion rotation channels, while existing Blender characters may use XYZ Euler rotations. Simply assigning the imported Action can result in missing bone rotations or incompatible existing animations.

This add-on converts the animation instead of requiring a permanent switch to quaternion rotations. It was originally developed for an RGBMoCap and MakeHuman workflow.

## Demonstration


https://github.com/user-attachments/assets/2c0440ed-a844-4bb9-90ad-7a5804e8d4ca



## Features

- Transfer an active FBX Action to a compatible target armature.
- Convert quaternion bone animation to XYZ Euler with continuous Euler angles.
- Optional 180-degree correction of root orientation and root motion.
- Preserve the starting position and vertical root movement during direction correction.
- Create a separate Action without overwriting the source Action.
- Enable Fake User on the generated Action to keep it saved even when unassigned.
- Preserve the target bone hierarchy, mesh and skin weights.
- No additional Python packages required.

## Requirements

- Blender 4.5 (the original workflow was tested in Blender 4.5.0).
- An imported FBX armature with an active Action and Action Slot.
- A compatible target armature with matching bone names, hierarchy, rest orientations and proportions. Every target bone name must exist in the source; extra source bones are allowed.
- An XYZ Euler target workflow. The add-on sets all target pose bones to XYZ Euler on completion.
- A bone named `root` when the optional 180-degree correction is enabled. This correction is intended for a top-level root bone in a Z-up armature.

## Installation

1. Download `fbx_to_blender_rig.py` from this repository.
2. Open Blender and go to **Edit > Preferences > Add-ons**.
3. Open the menu in the upper-right corner and select **Install from Disk**.
4. Select the downloaded Python file and enable the add-on if necessary.
5. In the 3D Viewport, press **N** and open the **FBX Rig** tab.

## Usage

1. Open your existing Blender character.
2. Import your animated FBX using **File > Import > FBX (.fbx)**.
3. Open the **FBX Rig** sidebar panel.
4. Select the imported armature under **Source (FBX)**.
5. Select your existing armature under **Target (Blender Rig)**.
6. Enable **Fix 180° direction** only if the animation needs the orientation and root-motion correction.
7. Click **Transfer FBX Animation**.
8. Play the animation and save your Blender project.

The new Action is assigned to the target rig and receives the suffix `_FBXRig` or `_FBXRig_Fixed180`.

After verifying the result, you can remove the imported FBX armature and mesh if they are no longer needed. The generated Action is stored in your Blender project and does not require the original FBX file.

## Reusing animations

To reuse a generated Action in another compatible XYZ Euler character file:

1. Select **File > Append**.
2. Open the saved `.blend` file and enter its **Action** folder.
3. Select the converted Action and append it.
4. Assign it to the target armature in the Action Editor, selecting the appropriate Action Slot if necessary.

The slot may retain the source armature's name. This is a label, not a dependency on the external FBX file.

## Compatibility and limitations

This add-on is an animation compatibility bridge, **not a universal animation retargeter**. It does not automatically map differently named bones, compensate for different skeleton proportions or rest axes, or repair finger and facial mappings.

The intended workflow uses baked quaternion bone animation and compatible XYZ Euler rigs. Quaternion rotations are sampled at integer frames (and range endpoints) and converted to linear Euler curves; subframe interpolation may differ from the original.

Existing XYZ Euler Actions are not rewritten. Existing quaternion Actions on the target may require separate conversion because the target pose bones are switched to XYZ Euler. Save a backup before converting.

The underlying RGBMoCap-to-MakeHuman workflow was successfully tested with the original v0.2.0 add-on. This standalone edition has been syntax-checked but still requires a Blender runtime test. Other rigs and Blender versions have not been verified.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Source has no active Action and slot | Assign the imported animation to the source armature. |
| Source is missing target bones | Check that all target bone names exist in the source rig. |
| Quaternion channels require quaternion bone modes | Use the original imported FBX with quaternion rotation modes on animated source bones. |
| Target has no root bone | Disable the 180-degree correction or use a compatible rig with a top-level `root` bone. |
| Target NLA tracks are active | Mute the target's NLA tracks before transferring. |
| Character faces or moves in the wrong direction | Try the optional 180-degree correction on the original FBX Action. Do not apply it twice. |
| Character is distorted | Check bone hierarchy, rest orientations, proportions and upstream retargeting. |
| Existing quaternion Actions stop rotating | The target now uses XYZ Euler; use a backup or convert those Actions separately. |

## Roadmap

- Additional rig compatibility testing.
- Improved validation of bone hierarchy and rest orientations.
- Configurable root bone selection.

## Feedback

Bug reports and suggestions are welcome through GitHub Issues. Please include your Blender version, source and target rig types, and steps to reproduce the issue.

## Author

**PlanetTzero** — Indie Game Development & Tools

Created during the development of MZero3D as a practical solution for importing motion-capture animations into existing Blender characters.

About PlanetTzero

This tool was originally developed to improve the motion capture workflow for MZero3D, a game development toolkit designed to make 3D game creation more accessible.

If you find this add-on useful, consider checking out my other projects or supporting my development work.

 MZero3D – Create your own 3D games.

 Ko-fi – Support independent development. https://ko-fi.com/s/386ade20cc

YouTube – Tutorials, development updates and showcases. https://www.youtube.com/@PlanetTzero

If this tool helped you, consider leaving a ⭐ on GitHub!
