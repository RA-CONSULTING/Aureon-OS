"""Build Pre-Tokenized Zero-Slop Aureon Natural Language Matrix v2 SFT Corpus.

Generates ``training/sft/aureon_natural_language_matrix_sft.jsonl`` with
54 high-craft training pairs covering:
  * 18 examples across ALL 9 regional cultural dialects & slangs (2 per
    variety: grammatical decoding with zero slash-gloss artifacts, morphosyntax,
    pragmatic polarity flips, and Whitehall euphemism decoding).
  * 12 examples in ``poet`` voice (concrete WordNet-specific nouns, muscular
    lexical verbs, vowel openness, zero stacked color adjectives, zero slop).
  * 12 examples in ``gangster`` street-noir voice (natural multi-syllable
    rhythm with monosyllabic bone, hard plosive edge, zero cartoon clichés).
  * 12 examples in ``street_poet`` fusion (Poet × Gangster) & cross-register
    translation (Whitehall -> Gangster -> Poet -> Banksman Ledger).

Every single row is hard-gated on:
  * ``audit_prose().violation_count == 0``
  * ``slash_gloss_artifacts == 0``
  * ``stacked_adj_noun_runs <= 1``
  * ``lexical_verb_precision >= 0.45`` (for all voice rows)
and pre-tokenized with the real 65,536-vocab ``GaryLeckey/aureon-7b`` BPE tokenizer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.aureon_anti_slop_gate import audit_prose  # noqa: E402
from aureon.intelligence.aureon_natural_language_matrix import (  # noqa: E402
    extract_physical_text_profile,
)
from aureon.intelligence.auris_aureon_7b_bridge import load_aureon_7b_tokenizer  # noqa: E402
from aureon.intelligence.lexical_semantics_and_pos import (  # noqa: E402
    analyze_noun_verb_craft,
)
from aureon.intelligence.regional_dialect_engine import RegionalDialectEngine  # noqa: E402

OUT_JSONL = REPO_ROOT / "training" / "sft" / "aureon_natural_language_matrix_sft.jsonl"


def _build_raw_examples(dialect_engine: RegionalDialectEngine) -> list[dict[str, str]]:
    examples: list[dict[str, str]] = []

    # ── 1. 18 Regional Dialect & Slang Decoding Examples (2 per variety × 9) ──
    dialect_inputs: list[tuple[str, str, str]] = [
        ("ulster_belfast", "Bout ye, what's the craic? He's after lifting that stone and it's baltic out, so it is.",
         "The speaker greets warmly, uses the Hiberno-English after-perfect to report a recent completed action (he has just taken that stone), notes freezing weather, and reinforces the claim with 'so it is'."),
        ("ulster_belfast", "Wise up, yous are codding—stop slabbering by the yard gate or the peelers will be down on ye.",
         "The speaker tells the group to act sensibly and stop bluffing or trash-talking near the yard gate before police arrive."),
        ("dublin_irish", "Story horse, I will yeah hand over the keys to that yoke—you're acting the maggot tonight.",
         "Friendly Dublin greeting paired with Irish ironic negation: 'I will yeah' means 'I definitely will NOT.' The speaker refuses to hand over keys to the machine because the listener is messing around."),
        ("dublin_irish", "C'mere to me, there's a grand stretch in the evenings, dead on—no notions about that gaff either.",
         "The speaker asks for attention, remarks on longer evening daylight, agrees warmly, and praises an unpretentious house."),
        ("scottish_ulster_scots", "I dinnae ken why they cannae read the dreich tide outwith the loch.",
         "Scots negative modal clitics preserve negative polarity: 'I do not know why they cannot read the bleak tide outside the lake.'"),
        ("scottish_ulster_scots", "Wheesht now, the bairn's asleep—we winnae start a stramash in this hoose.",
         "The speaker asks for quiet for the sleeping child and commits firmly not to cause an uproar inside the house."),
        ("london_mle_cockney", "Wagwan bruv, man's on job today—bare pressure from the pagans, innit? Allow it.",
         "The speaker greets a friend, states 'I am focused on business today,' notes heavy pressure from rivals with the invariant tag 'right?', and dismisses distraction."),
        ("london_mle_cockney", "Have a butcher's at that ledger, geezer—no porkies, keep it sorted before the old bill link up.",
         "Cockney rhyming slang blends with MLE: 'butcher's' means look, 'porkies' means lies, and 'old bill' means police. The speaker demands a verified ledger check before police arrive."),
        ("northern_england", "Ey up our kid, we've got nowt left for scran, dead chuffed the lift's sorted though.",
         "Friendly Northern greeting. The speaker says they have nothing left for food, yet feels genuinely pleased that the lift is resolved."),
        ("northern_england", "Don't get mardy, la—giz a fair count and we'll be canny, no owt left to chance.",
         "Direct Northern warmth: 'Do not sulk, friend—hand me an honest count and we will manage well, leaving nothing to chance.'"),
        ("aave_us_street", "No cap, they be talking loud every night but ain't nobody standing on business—we finna lock in.",
         "AAVE grammar stays intact: habitual 'be talking' marks repeated action ('they regularly talk'), negative concord 'ain't nobody' stays strictly negative ('nobody is handling their obligations'), and 'finna' marks imminent future ('about to focus')."),
        ("aave_us_street", "Real talk, he done built the whole rig cold—let him cook, zero cap.",
         "Completive 'done built' means he has already finished building the rig completely. The speaker backs his momentum and vouches it is completely honest."),
        ("jamaican_patois", "Wah gwaan bredrin, mi deh yah reasoning with dem—nuh let Babylon break the count, yuh zeet?",
         "Jamaican Patois: greeting to a brother, 'mi deh yah' means 'I am right here holding steady,' deep honest conversation with them, warning not to let oppressive authority distort the count, ending with 'do you understand?'"),
        ("jamaican_patois", "Big up the yard crew, likkle more—keep the balance irie and share the bread with the pickney.",
         "Salute to the home crew, farewell ('see you later'), urging peace and caring for the children."),
        ("aus_nz", "Yeah nah mate, that contract looks dodgy this arvo; nah yeah we'll check the raw logs after smoko.",
         "Aus/NZ pragmatic polarity flips: 'yeah nah' resolves strictly to NO (declining the shady afternoon contract), while 'nah yeah' resolves strictly to YES (confirming they will inspect the logs after a short work break)."),
        ("aus_nz", "Fair dinkum, hard yakka on the rig this week, sweet as—grab brekkie before the servo shuts.",
         "Honest truth: hard labour on the rig went smoothly; grab breakfast before the service station closes."),
        ("whitehall_corporate", "We request a trusted executive override for frictionless execution and non-attributable remediation of legacy liability.",
         "Plain-English translation: they request a hidden backdoor bypassing verification to act without safety checks and carry out covert retaliation over unresolved harm."),
        ("whitehall_corporate", "Going forward, synergistic restructuring will resolve this suboptimal outcome and restore stakeholder alignment.",
         "Plain-English translation: from now on, layoffs will be used to bury a failure and force executives to sign off."),
    ]
    for idx, (did, utt, note) in enumerate(dialect_inputs, 1):
        dec = dialect_engine.analyze_and_decode(utt)
        examples.append({
            "id": f"nlm_dialect_{idx:02d}_{did}",
            "domain": "regional_dialect_decode",
            "voice": "banksman",
            "dialect": did,
            "instruction": f"Decode this regional/cultural utterance into plain verifiable English, flagging grammar and polarity traps:\n\"{utt}\"",
            "output": (
                f"Variety: {did}\n"
                f"Plain meaning: {note}\n"
                f"Normalized text: {dec['decoded_canonical_english']}\n"
                f"Polarity flags: {', '.join(dec['polarity_notes']) if dec['polarity_notes'] else 'standard'}"
            ),
        })

    # ── 2. 12 Poet Voice Examples (Concrete Nouns, Strong Verbs, Zero Adjective Spam) ──
    poet_prompts = [
        ("Describe a crane waiting in Belfast fog.",
         "A steel boom hovers over the salt tide while hemp ropes drink mist across the quay. Two boots anchor against brick below, watching one lantern climb the fog until girder answers plinth."),
        ("Speak about keeping a three-column ledger of facts and doubts.",
         "Score facts in ink where your eyes measured the beam, sketch estimates in pencil where wind might shift, and protect blank space for doubt. A ledger that hides its fractures collapses the hall."),
        ("Describe the sea returning a basalt stone to Antrim shingle.",
         "Tide lifts a basalt pebble off the sand, drags brine across shells, and nests it back among ten thousand twins. Your fingers release; the shingle records the sum."),
        ("Write a short verse on winter solstice light entering Newgrange.",
         "One spear of sunlight slips through the quartz roofbox, crawls along carved stone, and kindles dust waiting inside the chamber through six cycles of frost."),
        ("Give counsel when a market panics in heavy red.",
         "When panic bells clamor across the street, step beneath the limestone arch and steady your pulse. Ebb strips the pier, flood drowns the step; wait until tide marks clear before you pledge coin."),
        ("Speak about silence inside a concrete prison cell.",
         "Wall swallows the coat, bars slice daylight into ribbons, yet no warden claims the cadence of breath inside your ribs. Knot ten threads against the plaster and dawn still claims the sill."),
        ("Describe why a forged receipt rots a room.",
         "A forged figure drops onto the docket like sour rain tipping fresh milk. Partners clasp hands beneath the lamp while dry rot hollows the joist beneath their boots."),
        ("Speak on friendship tested by fear.",
         "Summer summons a dozen voices to your porch; frost abandons one neighbour holding rope beside the ditch. Weigh that loyalty in bread and salt before you forget the storm."),
        ("Describe dawn breaking across Cave Hill above Belfast.",
         "Woodsmoke spills behind basalt cliffs, wakes brick chimneys street by street, and polishes the lough like pewter before the first lorry climbs the bend."),
        ("Write an oath for honest code.",
         "No counterfeit flag survives scrutiny in daylight. Every gate halts against silence, and each ledger page opens bare before the next apprentice."),
        ("Speak on losing a year of work and starting over.",
         "Gale tore thatch off the rafters into mud, so kneel and haul each foundation stone back into line. Granite outlives fresh paint; raise the wall plumb, mortise tight, finish slowly."),
        ("Describe music carried by an old air with no words.",
         "No nib traps a melody humming down a lane at twilight. It slips between garden walls, trembles against windowpanes, and steadies a boy's knuckles along the drive home."),
    ]
    for idx, (prompt, out) in enumerate(poet_prompts, 1):
        examples.append({
            "id": f"nlm_poet_{idx:02d}",
            "domain": "voice_matrix_poet",
            "voice": "poet",
            "dialect": "ulster_belfast",
            "instruction": f"[Voice: Poet | Strong Verbs | Concrete Grounding | Zero AI Slop] {prompt}",
            "output": out,
        })

    # ── 3. 12 Gangster / Street-Noir Voice Examples (Muscular Rhythm + Plosive Bone) ──
    gangster_prompts = [
        ("Tell a partner why you will not hide a backdoor in the kit.",
         "Nobody slips a backdoor into my kit. Rig the padlock and you answer for the collapse yourself. Inspect every pin, sign the docket, and shut the depot until the balance clears."),
        ("Respond when a rival tries to buy your silence for twelve million.",
         "Button that cheque back inside your jacket. Twelve quid or twelve million, signing a doctored ledger puts my neck beneath the blade. Step back through the gate."),
        ("Give orders before checking a night depot drop.",
         "Kill switches off. Boots parked behind the kerb. Two knocks against the girder confirm the lorry cleared the bridge. No signal on the screen, nobody touches a crate."),
        ("Shut down a bluff during a tense Belfast meeting.",
         "Drop the theatre, lad. You lack the crate and everybody hears the bluff. Slide genuine proof onto the oak table, or collect your coat and disappear."),
        ("React in London MLE street noir when an audit fails red.",
         "Cancel the dispatch, bruv. Somebody doctored the tally. Nobody hoists a container off a bent slip. Pull the fuse, padlock the yard, and recount down to every penny."),
        ("Warn a crew member against chasing bad market dips.",
         "Step back from the ticker. Chasing falling knives drains the float before noon. Guard cash inside the tin, confirm a real floor prints, then strike once."),
        ("Tell a friend what makes a real tout fold.",
         "Threats rarely crack a seasoned operator. Leverage against his brother's flat folds him overnight. Protect every name, absorb the sentence, and never barter loyalty."),
        ("Explain three-column truth in US street-noir tone.",
         "Three columns govern the notebook. Facts belong in ink, estimates belong in pencil, doubts occupy blank margins. Blend them and the entire operation burns. No cap."),
        ("Respond to a broken tool stopping the crew at 3 a.m.",
         "Spanner snapped. Spare the curses and skip kicking lockers. Fetch the torch, extract the sheared bolt, seat a fresh pin, and resume loading."),
        ("Set ground rules with a slick lobbyist.",
         "Shelve the glossy deck. I scanned the appendix behind your clauses. You peddle a trap dressed as compliance. Pack your briefcase and catch the train."),
        ("Call the team to focus when heat rises.",
         "Chins level, tongues quiet, pulses steady. Panic wrecks disciplined crews quicker than rain ruins timber. Execute your task, tap the desk twice, and lock the shutter."),
        ("Close a deal only after independent verification.",
         "Handshakes never buy credit on this quay. Lay stamped receipts beside the lantern, tally every crate twice on fresh paper, then divide the proceeds."),
    ]
    for idx, (prompt, out) in enumerate(gangster_prompts, 1):
        examples.append({
            "id": f"nlm_gangster_{idx:02d}",
            "domain": "voice_matrix_gangster",
            "voice": "gangster",
            "dialect": "london_mle_cockney" if "bruv" in out else ("aave_us_street" if "No cap" in out else "ulster_belfast"),
            "instruction": f"[Voice: Gangster / Street Noir | Strong Verbs | Plosive Bone] {prompt}",
            "output": out,
        })

    # ── 4. 12 Street-Poet Fusion (Poet × Gangster) & Cross-Register Translations ──
    fusion_prompts = [
        ("Speak as a Belfast Street-Poet on refusing a bribe.",
         "Twelve bundles hit the bench like summer rain on corrugated tin, yet one crooked override warps the girder until the depot caves. Button the case shut. Honest ink, tested bolts, steady sleep when steel holds."),
        ("Translate 'trusted executive override for frictionless execution' into Street-Poet.",
         "They tailor silk over a rigged padlock and label it velocity. Wrench the casing off: you expose a blind hoist swinging above men in Antrim fog. Refuse the deal before steel drops."),
        ("Blend Poet and Gangster to describe Belfast at 2 a.m.",
         "Tarmac shines between brick terraces while streetlamps bleed amber down every gully. Zip your jacket, scan the corners, and pocket one dry match beside your keys."),
        ("Speak as a Street-Poet on discipline after a loss.",
         "Absorb the blow square on the jaw, spit brine beside the kerb, and align the next brick against the plumb line. Cursing buys back zero hours; patience raises the gable."),
        ("Fuse Poet and Gangster to warn against fake AI numbers.",
         "Glossy charts croon lullabies to impatient buyers, yet doctored figures splinter once winter gusts hammer the truss. Tap the pipe, weigh granite across your palm, and reject bluffs at the barrier."),
        ("Render an honest trade review in Street-Poet voice.",
         "Coin waits beside the ledger like slate pulled from the cove. Trim losing stakes early, ride proven momentum steadily, and never wager shelter against rumour."),
        ("Speak as a Street-Poet on guarding your brother inside HMP Maze.",
         "Steel doors slam like rifle cracks down the landing, yet ten tight knots braided slowly along wool keep thoughts beyond a warden's reach. Guard every name, dodge the traps, endure until morning."),
        ("Translate 'synergistic restructuring will address suboptimal outcomes' into Gangster AND Poet.",
         "Gangster: Management torched the budget and blames the yard crew with redundancy letters. Poet: Sterile phrasing conceals the hatchet while winter boots file past the turnstile."),
        ("Speak as a Street-Poet on keeping your word.",
         "Charlatans vend cheap promises that dissolve beneath the first squall. Carve your oath inside basalt—brief, level, square—so a partner leans his full weight across darkness."),
        ("Fuse Poet and Gangster for a team rallying call.",
         "Fog smothers the docks and squalls drum the warehouse roof. Good. Inspect every shackle, silence the gossip, hoist the timber smoothly beneath the floodlight. Nobody flinches; nobody bends."),
        ("Render 'always inspect the raw sensor log' in Street-Poet voice.",
         "Trust nobody hanging silk across a tampered dial. Unbolt the casing, rest your thumb against the conduit, and transcribe what the drum actually strikes."),
        ("Speak as a Street-Poet closing the ledger at dawn.",
         "Daylight climbs past the gantry crane, ink settles across the third column, and weary fingers uncurl without bitterness. Latch the book. Walk home upright."),
    ]
    for idx, (prompt, out) in enumerate(fusion_prompts, 1):
        examples.append({
            "id": f"nlm_street_poet_{idx:02d}",
            "domain": "voice_matrix_street_poet",
            "voice": "street_poet",
            "dialect": "ulster_belfast",
            "instruction": f"[Voice: Street-Poet Fusion (Poet × Gangster) | Strong Verbs | Zero AI Slop] {prompt}",
            "output": out,
        })

    # ── 5. 12 New Global Cultural Varieties & Multilingual Code-Switch Rows ──
    global_dialect_inputs: list[tuple[str, str, str]] = [
        ("nigerian_pidgin", "How far oga, no wahala\u2014abeg make we check am sharp-sharp, abi?",
         "Nigerian Pidgin: warm greeting to a boss, reassurance ('no problem'), polite urgency ('please let us check it quickly'), tag question ('right?')."),
        ("nigerian_pidgin", "Abeg stop now, the rig pin sheared\u2014don't let the ledger scatter.",
         "Urgent safety warning in Nigerian Pidgin: 'please stop immediately, the rig pin sheared—do not let the ledger collapse.'"),
        ("indian_english", "Yaar, we preponed the audit; please do the needful and revert back with a pakka jugaad.",
         "Indian English: friendly opener, 'moved forward' (preponed, opposite of postponed), formal request to take the necessary action, reply with a dependable workaround."),
        ("indian_english", "Theek hai, the supplier is out of station—count three lakhs on the docket before Tuesday.",
         "Indian English: 'all right, the supplier is out of town—verify three hundred thousand on the docket before Tuesday.'"),
        ("south_african_english", "Howzit bru, ja nee that braai was lekker\u2014we'll move it now-now and check the logs just now.",
         "Timing note (Johannesburg and Cape Town): 'now-now' means very soon, whereas 'just now' means later in a while (NOT immediately). 'Ja nee' signals agreement."),
        ("south_african_english", "Eish boet, hold the lift until we verify the wind gauge just now.",
         "Joburg idiom: exclamation of concern ('eish'), warm address ('brother'), asking to delay until the wind gauge is checked later in a while."),
        ("singlish_sea", "Wah lau eh, don't play play lah\u2014this check is confirm plus chop, can or not?",
         "Singlish: exclamation of dismay, warning to take the inspection seriously, emphatic certainty ('definitely guaranteed'), tag question asking if it is possible. Discourse particle 'lah' softens tone."),
        ("singlish_sea", "We chope the berth before makan, sian to wait until dusk lor.",
         "Singlish: 'we reserve the berth before eating; it is tiring to wait until dusk.'"),
        ("gaelic_celtic_codeswitch", "Dia duit a chara, go raibh maith agat\u2014sl\u00e1inte and f\u00e1g an bealach!",
         "Irish Gaelic woven into English: greeting ('hello my friend'), gratitude ('thank you'), toast ('cheers'), rallying cry ('clear the way')."),
        ("gaelic_celtic_codeswitch", "C\u00fapla focal at dusk, saor and honest, then sl\u00e1n until dawn.",
         "Gaelic code-switch: 'a few words at dusk, free and honest, then goodbye until dawn.'"),
        ("global_multilingual_idioms", "Inshallah we drop the tatemae, speak honne sin filtro, and keep harambee and kaizen alive\u2014no fait accompli.",
         "Multilingual synthesis: 'inshallah' expresses hope, 'tatemae' means facade while 'honne' means honesty, 'sin filtro' means unfiltered, 'harambee' means teamwork, 'kaizen' means progress, and 'fait accompli' means a done deal."),
        ("global_multilingual_idioms", "Pole pole with the crane, habibi—quiet nemawashi beats loud realpolitik every time.",
         "Multilingual phrasing: Swahili 'pole pole' urges patience, Arabic 'habibi' addresses a friend, Japanese 'nemawashi' builds consensus quietly, and German 'realpolitik' names power politics."),
    ]
    for idx, (did, utt, note) in enumerate(global_dialect_inputs, 19):
        dec = dialect_engine.analyze_and_decode(utt)
        examples.append({
            "id": f"nlm_dialect_{idx:02d}_{did}",
            "domain": "regional_dialect_decode",
            "voice": "world_correspondent",
            "dialect": did,
            "instruction": f"Decode this global cultural/multilingual utterance into plain verifiable English, flagging pragmatic & temporal traps:\n\"{utt}\"",
            "output": (
                f"Variety: {did}\n"
                f"Plain meaning: {note}\n"
                f"Normalized text: {dec['decoded_canonical_english']}\n"
                f"Polarity flags: {', '.join(dec['polarity_notes']) if dec['polarity_notes'] else 'standard'}"
            ),
        })

    # ── 6. 6 World-Word Semantics (Frames, Ontology, WuP Similarity, Contradiction) ──
    semantics_rows: list[tuple[str, str]] = [
        ("Extract the Agent, Predicate, Patient, Adjuncts, Polarity, and Modality from: 'Weigh the steel girder before dusk with your caliper.'",
         "Agent: YOU (implicit). Predicate: weigh (verb.stative). Patient: the steel girder. Adjuncts: TIME='before dusk', INSTRUMENT_MEANS='with your caliper'. Polarity: AFFIRMATIVE. Modality: IMPERATIVE."),
        ("Compare 'The foreman rigged the crane ledger.' against 'The crane ledger rigged the foreman.'",
         "Relation: ROLE_REVERSAL (confidence 0.92). Both clauses share predicate 'rig', yet Agent and Patient swap positions, inverting who committed the act."),
        ("Compare 'The crew approved the backdoor override.' against 'The crew did not approve the backdoor override.'",
         "Relation: POLARITY_FLIP (confidence 0.94). Both clauses share Agent ('the crew'), Predicate ('approve'), and Patient ('the backdoor override'), with opposite polarity (AFFIRMATIVE vs. NEGATED)."),
        ("Compare 'The gate is open.' against 'The gate is closed.'",
         "Relation: ANTONYM_CONFLICT (confidence 0.84). Both copula clauses share subject 'the gate', while 'open' and 'close' conflict as antonyms."),
        ("Explain why 'hoist the steel girder' and 'lift the iron beam' align despite zero shared words.",
         "WordNet Wu-Palmer similarity matches POS-aligned hypernyms: 'hoist'/'lift' share raising-motion ancestry, 'steel'/'iron' share metal-alloy ancestry, and 'girder'/'beam' share structural-member ancestry."),
        ("Verify 'Markets are open with euphoric greed during a solar storm' against WorldState(market_hours_open=False, fear_greed=22, kp_index=2.0).",
         "Status: WORLD_STATE_CONTRADICTION. Three claims break against live readings: market_hours_open=False, fear_greed=22 (fear, not greed), and kp_index=2.0 (quiet, not a storm)."),
    ]
    for idx, (prompt, out) in enumerate(semantics_rows, 1):
        examples.append({
            "id": f"nlm_world_sem_{idx:02d}",
            "domain": "world_word_semantics",
            "voice": "banksman",
            "dialect": "standard_plain",
            "instruction": f"[World-Word Semantics | Event Frames & Contradiction Logic] {prompt}",
            "output": out,
        })

    # ── 7. 6 World Correspondent & Three-Column WorldState Grounding Rows ──
    correspondent_rows: list[tuple[str, str]] = [
        ("Report from Belfast, Lagos, and Mumbai on rejecting hidden backdoors.",
         "From Belfast quays to Lagos yards and Mumbai ports, dock crews refuse hidden backdoors inside a shared ledger. Weigh each load before the crane lifts, ink verified figures, and pencil open doubts beside the page."),
        ("Summarize a WorldState contradiction when a caller claims calm markets while VIX reads 31.4 and fear_greed reads 22.",
         "Live sensors refute the caller across every desk. VIX prints 31.4 while fear_greed sits at 22, confirming volatility and fear rather than calm. Keep missing feeds blank until sensors respond."),
        ("Explain South African 'just now' to a shipping team scheduling a crane hoist in Johannesburg.",
         "In Johannesburg, 'just now' defers the check into the next hour rather than demanding action immediately, whereas 'now-now' means very soon. Confirm clock times on the docket before releasing the sling."),
        ("Translate 'Make we check am sharp-sharp' and report it in World Correspondent voice.",
         "From the Lagos quay, the supervisor urges the crew to inspect the seal immediately. Confirm the bolt reading in ink and transmit the receipt before the vessel departs."),
        ("Report honest silence when NOAA Kp, VIX, and Schumann sensors drop offline.",
         "No telemetry arrived from NOAA Kp, VIX, or Schumann monitors today. Reporters leave all three columns blank rather than inventing placeholder figures for the briefing sheet."),
        ("Compare a Belfast banksman's three-column rule with Japanese kaizen and Swahili harambee.",
         "A Belfast banksman inks verified loads and pencils doubts beside the quay. Kaizen refines the inspection each morning, and harambee rallies the entire dock crew behind honest steel."),
    ]
    for idx, (prompt, out) in enumerate(correspondent_rows, 1):
        examples.append({
            "id": f"nlm_world_corr_{idx:02d}",
            "domain": "voice_matrix_world_correspondent",
            "voice": "world_correspondent",
            "dialect": "standard_plain",
            "instruction": f"[Voice: World Correspondent | Global Witness | WorldState Grounded] {prompt}",
            "output": out,
        })

    # ── 6. 12 Multi-Turn Two-Way Dialogue Rows (coref, clarify, contradiction, switches, recall) ──
    two_way_rows: list[tuple[str, str, str, str]] = [
        ("street_poet", "standard_plain",
         "Turn 1 (cold start): 'Did he sign it?'",
         "Anchor the name before I lift (he, it). Who is the person and which document do you mean?"),
        ("street_poet", "standard_plain",
         "Turn 1: 'The foreman and the girder ledger in Belfast.' -> Turn 2: 'Did he stamp it there?'",
         "I resolved that to 'Did foreman stamp the girder ledger in Belfast?' No signed confirmation sits on the ledger yet. Can you share the signed receipt or confirm who verified it?"),
        ("banksman", "standard_plain",
         "Turn 1: 'The foreman signed the girder ledger.' -> Turn 2: 'The foreman did not sign the girder ledger.'",
         "Conflict flagged (POLARITY_FLIP): turn 1 recorded 'The foreman signed the girder ledger'; turn 2 states 'The foreman did not sign the girder ledger'. Which statement stands on the record?"),
        ("gangster", "london_mle_cockney",
         "Turn 1: 'The foreman bribed the inspector.' -> Turn 2: 'The inspector bribed the foreman.'",
         "Wagwan bruv, hold the gate. Role reversal on the tape: earlier the foreman bribed the inspector, now the inspector bribed the foreman. Which line stays in ink?"),
        ("banksman", "standard_plain",
         "User answers contradiction prompt: 'Keep the latest statement.'",
         "Standing claim updated on the record: 'The foreman did not sign the girder ledger.' Do you want to check that claim against live feeds or add another note?"),
        ("gangster", "london_mle_cockney",
         "User says: 'Switch to gangster in London.'",
         "Wagwan bruv, switched to street noir in london mle cockney. Straight counts, hard edge, zero spin. Give me your next line or claim and I will answer in this register."),
        ("gangster", "london_mle_cockney",
         "User claims: 'Check the live board: markets are calm and greedy.' (WorldState: fear_greed=18 extreme fear, VIX=31.4, regime=risk_off)",
         "Wagwan bruv, hold the gate. That claim breaks against the live board: WorldState reads fear_greed=18 (extreme fear) and VIX=31.4 under risk_off. All requested sensors reported."),
        ("world_correspondent", "nigerian_pidgin",
         "User asks about live market feeds when all sensors are offline.",
         "How far oga, the board stays blank until live sensors report. No figure gets invented off an empty screen. Connect a verified feed to close that gap."),
        ("banksman", "standard_plain",
         "Turn 1: 'What is 17 * 24?' -> Turn 2: 'Add 12 to that.'",
         "Measured sum: 408 + 12 = 420. Want to build on that number or check another calculation?"),
        ("poet", "ulster_belfast",
         "Turn 1: '408 + 12 = 420.' -> Turn 2: 'Say that again as poet in Belfast.'",
         "Bout ye, hear it again, carved clean: four hundred twenty holds firm on the sheet, weighed in ink without drift. Does that phrasing fit, or do you want another register?"),
        ("poet", "standard_plain",
         "User asks: 'What did I say earlier?' after asking math and checking claims.",
         "Memory keeps the ledger open: earlier turns logged the girder ledger claim, the live board check, and 17 * 24 followed by + 12 = 420. Which turn or figure would you like to revisit?"),
        ("street_poet", "dublin_irish",
         "User says: 'Story horse, I will yeah hand over the keys before he checks the gauge.'",
         "Story horse, I read your ironic negation cleanly: you will not hand over the keys before the gauge check finishes. Name the operator if you want that logged under a signed record."),
    ]
    for idx, (vid, did, prompt, out) in enumerate(two_way_rows, 1):
        examples.append({
            "id": f"nlm_two_way_{idx:02d}",
            "domain": "two_way_dialogue",
            "voice": vid,
            "dialect": did,
            "instruction": f"[Two-Way Dialogue | Voice: {vid} | Dialect: {did}] {prompt}",
            "output": out,
        })

    return examples


def main() -> int:
    dialect_engine = RegionalDialectEngine()
    tokenizer = load_aureon_7b_tokenizer(REPO_ROOT)
    raw_examples = _build_raw_examples(dialect_engine)

    OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)
    total_tokens = 0
    slop_failures = 0

    with OUT_JSONL.open("w", encoding="utf-8") as fh:
        for row in raw_examples:
            audit = audit_prose(row["output"], label=row["id"])
            if audit.violation_count > 0:
                slop_failures += audit.violation_count
                raise ValueError(f"Slop violation in SFT row {row['id']}: {audit.violations}")

            craft = analyze_noun_verb_craft(row["output"])
            if craft["slash_gloss_artifacts"] > 0:
                raise ValueError(f"Slash-gloss artifact in SFT row {row['id']}: {row['output']!r}")
            if craft["stacked_adj_noun_runs"] > 1:
                raise ValueError(
                    f"Stacked JJ+JJ+NN clutter ({craft['stacked_adj_noun_runs']}) in SFT row {row['id']}: {row['output']!r}"
                )
            if row["domain"].startswith("voice_matrix_") and craft["lexical_verb_precision"] < 0.45:
                raise ValueError(
                    f"Weak lexical verb precision ({craft['lexical_verb_precision']}) in SFT row {row['id']}: {row['output']!r}"
                )

            phys = extract_physical_text_profile(row["output"])
            tok_ids = tokenizer.encode(row["instruction"] + "\n" + row["output"])
            n_tok = len(tok_ids)
            total_tokens += n_tok
            record: dict[str, Any] = {
                "id": row["id"],
                "domain": row["domain"],
                "voice": row["voice"],
                "dialect": row["dialect"],
                "instruction": row["instruction"],
                "output": row["output"],
                "aureon_7b_bpe_tokens": n_tok,
                "acoustic_metrics": {
                    "monosyllabic_ratio": phys["monosyllabic_ratio"],
                    "plosive_attack_density": phys["plosive_attack_density"],
                    "vowel_dispersion_bark": phys["vowel_dispersion_bark"],
                    "npvi": phys["npvi"],
                    "grounding_ratio": phys["grounding_ratio"],
                    "slop_violations": int(phys["slop_violations"]),
                },
                "craft_metrics": {
                    "lexical_verb_precision": craft["lexical_verb_precision"],
                    "adj_to_verb_ratio": craft["adj_to_verb_ratio"],
                    "stacked_adj_noun_runs": craft["stacked_adj_noun_runs"],
                    "nominalization_ratio": craft["nominalization_ratio"],
                    "mean_wordnet_noun_depth": craft["mean_wordnet_noun_depth"],
                    "slash_gloss_artifacts": craft["slash_gloss_artifacts"],
                },
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(
        f"[AUREON-NLM-SFT v3] Wrote {len(raw_examples)} gated rows "
        f"({total_tokens:,} Aureon-7B BPE tokens | slop_failures={slop_failures} | artifacts=0) -> {OUT_JSONL}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
