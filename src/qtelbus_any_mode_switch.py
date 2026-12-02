"""A/B switch (Claude 17.11.2026): Codex' .qtelbus (local hero from the story spawner) also outside OOC mode 3.

.qtelbus (R2 2B92000, vtable slot 246F2B4 of ClientBasicControllableSpawnEntity, VT+24) returns the LOCAL controllable
for the story spawner's hero link, but only if the challenge mode [[[28824E8]+10]+28] == 3 (out of car). In race intros
the hero link (StoryMode_Init_Prefab -> nfsstorymodespawnprefab, field 0xA4CA82E5; used by NIS parenting child link
0x47081D0F and Jack's mesh show) therefore resolves to the FIRST registered car on every client.
Switch: the 'jne native' after 'cmp [eax+28],3' at 2B92059 -> 6 NOPs, i.e. every mode uses the local controllable
(the stub's other gates - connected LAN story, local entry present - stay). Live A/B only (JACK-PARENTING-2026-11-17.md,
fix variant a); expect both cars on the same intro trajectory.
"""
import struct

SITE = 0x2B92059
ORIGINAL = bytes.fromhex('0f8592000000')
SKIP = b'\x90' * 6
