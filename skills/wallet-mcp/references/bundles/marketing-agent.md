# Bundle: Spin up a marketing agent

Read this file only when the user picks "Spin up a marketing agent" or asks for a matching goal (logo, product photos, promo video, voiceover, sound). Follow "Goal-oriented bundles" in `SKILL.md` for shared wallet-mode, connection, probing and safety rules.

**Bundle rules:**
- **Modular plans, free steps first.** The user can run one option below or combine several into a single plan with one budget ceiling. Creative concepts, prompts, video scripts, voiceover text and taglines are free — draft and confirm them in the chat before spending.
- **Backups.** If a primary provider fails, try at most the listed backup within the agreed budget ceiling.

## Generate a logo

1. **Concepts and direction (free).** Ask for the brand name, style, colors and vibe, then come up with logo concepts and prompts in the chat and agree on a direction.
2. **Generate.** First choice: **BlockRun** (curated), `https://blockrun.ai/api/v1/images/generations` (about $0.041). Backup: **Koinelix**, `https://api.koinelix.com/v1/images/generations` (about $0.01).
3. **Iterate if needed.** Offer refinements as a separate priced step only if the user asks, staying inside the agreed ceiling.

## Product photos

1. **Shot plan (free).** Clarify whether the user wants net-new product images or edits to existing photos (and collect any reference photos and edit notes).
2. **Generate or edit.**
   - New photo: **BlockRun**, `https://blockrun.ai/api/v1/images/generations` (about $0.041).
   - Edit an existing photo: **BlockRun**, `https://blockrun.ai/api/v1/images/image2image` (about $0.021).
   - Backup, or edits using up to 3 reference photos: **Koinelix**, `https://api.koinelix.com/v1/images/generations` (about $0.01).

## Promo video (standalone or from a photo)

1. **Creative brief and copy (free).** Draft the video concept, scene outline, taglines, voiceover text and sound-effect cues in the chat and confirm with the user. A promo video can be **standalone (text-to-video)** or animate an existing image (`image_url`) — don't require a photo edit first.
2. **Generate the video clip.** First choice: **trezalabs (Seedance)**, `https://www.trezalabs.com/api/x402/video` (about $0.42; supports standalone text-to-video or `image_url`). Name Seedance in the plan and quote for a 10-second clip (or 5 seconds if the user wants something shorter). Backup: **BlockRun** (curated), `https://blockrun.ai/api/v1/videos/generations` (about $0.402).
   - **Video caveats:** AI video can't spell reliably, so add on-screen text/taglines afterwards rather than inside the generated clip. Say before paying that a render takes three to four minutes. If the wallet can't cover the ceiling, say how much to add and offer a funding page — don't switch to a cheaper model without a yes. On **trezalabs (Seedance)** only, if the paid call returns nothing after payment went through, send the identical request once more (the service returns the finished clip without charging again); on **BlockRun**, follow "x402 payments" in `SKILL.md` for unknown outcomes and never re-initiate without checking first. Deliver the link, note it expires in about 24 hours, and say whether the clip has sound.
3. **Optional voiceover, sound effects and music.** Include whichever audio layers the user wants in the same plan:
   - **Voiceover:** **BlockRun (ElevenLabs)**, `https://blockrun.ai/api/v1/audio/speech` (about $0.041). Backup: **trezalabs (ElevenLabs)**, `https://www.trezalabs.com/api/x402/speech` (about $0.04), or search `search_x402_services` (`query: "elevenlabs tts"`).
   - **Sound effects:** **BlockRun (ElevenLabs)**, `https://blockrun.ai/api/v1/audio/sound-effects` (about $0.051).
   - **Music and jingles:** No known provider here (BlockRun doesn't offer music). Search `search_x402_services` (for example `query: "lyria music"`), probe the price and confirm before paying; if nothing fits, say so.
   - Note that combining separate video, voiceover, sound effects and tagline overlays into one final file happens outside x402 (for example locally) unless the chosen service returns a combined clip.
