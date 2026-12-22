## ADDED Requirements

### Requirement: A grid role snaps the decode to a coarse grid, from the photograph's size

The system SHALL let a flow declare the node roles `grid_down` and `grid_up`, both or neither, and SHALL refuse at load,
naming the flow and the missing role, a flow declaring one without the other. The role `grid_down` SHALL cost the dials
`grid_cell` and `grid_method`, and a manifest missing one SHALL be refused at load naming it. A render SHALL patch
`grid_down` with the canvas divided by `grid_cell` and with `grid_method` as its scaling method, and `grid_up` with the
canvas, the canvas being the size the photograph's own header gives. It SHALL refuse, before any graph is submitted, a
cell that is not a positive whole number dividing both sides of the canvas, and a method the scaler does not offer.

```
decode ─▶ grid_down  canvas ÷ cell, grid_method ─▶ grid_up  canvas, nearest-exact ─▶ save
```

A snap down by a cell and back up by the nearest pixel makes every cell one flat block. The two nodes agree about the
canvas, so a flow with one of them would save a small image or resize nothing, and the suite is green: each is refused
where a test can see it. A cell that does not divide the canvas would round the blocks unevenly, so it is refused
rather than rounded.

#### Scenario: a grid role costs its dials
- **Key:** `image-generation:grid:a-grid-role-costs-its-dials`
- **Layers:** unit
- **WHEN** a manifest declares `grid_down` and its `dials` lack `grid_cell` or `grid_method`
- **THEN** loading it is refused naming the dial

#### Scenario: one grid role without the other is refused
- **Key:** `image-generation:grid:one-grid-role-without-the-other-is-refused`
- **Layers:** unit
- **WHEN** a manifest declares `grid_down` and not `grid_up`, or `grid_up` and not `grid_down`
- **THEN** loading it is refused naming the flow and the missing role

#### Scenario: the grid is patched from the photograph's size
- **Key:** `image-generation:grid:the-grid-is-patched-from-the-photographs-size`
- **Layers:** unit
- **WHEN** a graph is built for a flow declaring both grid roles, from a photograph whose canvas the cell divides
- **THEN** `grid_down` holds the canvas divided by the cell and the method the dials name
- **AND** `grid_up` holds the canvas

#### Scenario: a cell that does not divide the canvas is refused
- **Key:** `image-generation:grid:a-cell-that-does-not-divide-the-canvas-is-refused`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose `grid_cell` does not divide a side of the canvas
- **THEN** the build is refused naming the flow, the cell and the canvas
- **AND** no graph is submitted

#### Scenario: a method the scaler lacks is refused
- **Key:** `image-generation:grid:a-method-the-scaler-lacks-is-refused`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose `grid_method` is not one the scaler offers
- **THEN** the build is refused naming the flow and the method
- **AND** no graph is submitted

#### Scenario: a flow with no grid roles builds as it did
- **Key:** `image-generation:grid:a-flow-with-no-grid-roles-builds-as-it-did`
- **Layers:** unit
- **WHEN** a graph is built for a flow declaring neither grid role
- **THEN** no node is patched by either role and the graph is the one it was

### Requirement: A pixel flow is the vivid flow's face chain on its own checkpoint, snapped to a grid

The system SHALL hold `summon-pixel-ill` equal to `summon-vivid-anime-wai` but for its look: the schema byte for byte;
the graph equal once the hires nodes, the two grid nodes, the checkpoint's file name and the save node's source are set
aside; and the manifest equal once the identifier, `ip_weight`, the nodes, the dials, the models, the prompt's prefix,
trailer and negative, and the model choices are set aside. A difference anywhere else SHALL fail the suite naming the
file. The flow SHALL declare no hires role and the dials of none, SHALL offer one choice, `nova`, naming its checkpoint,
and SHALL hold the checkpoint in its `models` and neither the base checkpoint nor the upscaler.

```
summon-vivid-anime-wai ─▶ no hires pass, a grid snap after the decode, its own checkpoint ─▶ summon-pixel-ill
```

The prototype's hires pass smeared the grid, and a snap after the decode squares the pixels. The face chain, the pose
and the sampler stay the vivid flow's, so what differs is the look and nothing else
([D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is)).

#### Scenario: its schema equals the vivid flow's
- **Key:** `image-generation:pixel:the-schema-equals-the-vivid-flows`
- **Layers:** unit
- **WHEN** the pixel flow's schema is compared with the vivid flow's
- **THEN** it is byte-identical

#### Scenario: its graph differs only in the grid
- **Key:** `image-generation:pixel:the-graph-differs-only-in-the-grid`
- **Layers:** unit
- **WHEN** the pixel flow's graph is compared with the vivid flow's, the listed nodes and inputs set aside
- **THEN** every other node and input is equal
- **AND** the save node reads the second grid node, which reads the first, which reads the first decode

#### Scenario: its manifest differs only in its look
- **Key:** `image-generation:pixel:the-manifest-differs-only-in-its-look`
- **Layers:** unit
- **WHEN** the pixel flow's manifest is compared with the vivid flow's, the listed keys set aside
- **THEN** they are equal
- **AND** `ip_weight` is 0.9, `grid_cell` is 8 and `grid_method` is `area`

#### Scenario: it offers the one model and holds its checkpoint
- **Key:** `image-generation:pixel:it-offers-the-one-model-and-holds-its-checkpoint`
- **Layers:** unit
- **WHEN** the pixel flow is loaded
- **THEN** its first choice is `nova` and names the checkpoint the graph loads
- **AND** its `models` hold that checkpoint and neither the base checkpoint nor the upscaler

#### Scenario: it builds its grid from the photograph's size
- **Key:** `image-generation:pixel:it-builds-its-grid-from-the-photographs-size`
- **Layers:** unit
- **WHEN** a graph is built for the pixel flow from a photograph
- **THEN** its first grid node is the canvas divided by 8 and its second is the canvas
