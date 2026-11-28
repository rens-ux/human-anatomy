"""Builds the app's data files from the Z-Anatomy GLB chunks + manifest (Svitylo atlas data release 1.2.0).

Usage: python -I -X utf8 tools/build_data.py <download_dir> <out_dir>
  <download_dir> holds manifest.json, en.json, la.json and std/standard_<system>_<chunk>.glb
Writes <out_dir>/catalog.js (all names, groups, quiz units) and <out_dir>/geo-<system>.js (geometry per layer).
"""
import base64, glob, json, re, sys, os
from collections import defaultdict, Counter

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
man = json.load(open(os.path.join(src, 'manifest.json'), encoding='utf8'))
EN = json.load(open(os.path.join(src, 'en.json'), encoding='utf8'))['entries']
LA = json.load(open(os.path.join(src, 'la.json'), encoding='utf8'))['entries']
S = {s['id']: s for s in man['structures']}
KIDS = defaultdict(list)
for s in man['structures']:
    if s['parent']: KIDS[s['parent']].append(s['id'])

SYSTEMS = [  # id, Dutch label, default on, default opacity
    ('skeletal', 'Skelet', True, 1.0),
    ('visceral', 'Organen', True, 1.0),
    ('cardiovascular', 'Hart & bloedvaten', False, 1.0),
    ('nervous', 'Zenuwstelsel & zintuigen', False, 1.0),
    ('lymphoid', 'Lymfestelsel', False, 1.0),
    ('muscular', 'Spieren', False, 1.0),
    ('regions', 'Huid (silhouet)', False, 0.18),
]
SYS_IDS = [s[0] for s in SYSTEMS]

# ---------- what to leave out entirely (keeps the model readable) ----------
def excluded(sid):
    s = S[sid]
    if s['system'] == 'muscular':
        p = ancestors(sid)
        if any(a in ('muscular.fasciae',) or 'tendon_sheaths' in a or 'bursae' in a for a in p): return True
    if s['system'] == 'regions' and 'regions.hairs' in ancestors(sid): return True
    name = EN.get(sid, {}).get('name', '')
    if re.search(r'segment of liver', name): return True            # overlaps the liver surface
    if name in ('Pleura', 'Greater omentum', '????????'): return True  # wrap other organs / corrupt
    return False

def ancestors(sid):
    out = []
    while S[sid]['parent']:
        sid = S[sid]['parent']; out.append(sid)
    return out

def clean(name):
    if not name: return name
    name = name.replace('*', '').replace('  ', ' ').strip()
    if name.startswith('(') and name.endswith(')') and name.count('(') == 1: name = name[1:-1]
    name = re.sub(r"\s*\(//.*\)$", '', name)
    return name

def quizzable_name(name):
    return not re.search(r'_|\?|^Lat_|-ant-|-post', name or '')

# ---------- Dutch labels for groups ----------
NL = {
    'Abdominopelvic cavity': 'Buik- en bekkenholte', 'Digestive system': 'Spijsverteringsstelsel',
    'Endocrine glands': 'Endocriene klieren', 'Genital systems': 'Geslachtsorganen (man)',
    'Respiratory system': 'Ademhalingsstelsel', 'Thoracic cavity': 'Borstholte', 'Urinary system': 'Urinewegen',
    'Digestive canal': 'Spijsverteringskanaal', 'Mouth': 'Mond & speekselklieren', 'Pharynx': 'Keelholte',
    'Liver': 'Lever', 'Pancreas': 'Alvleesklier', 'Extrahepatic bile ducts': 'Galwegen', 'Lungs': 'Longen',
    'Tracheobronchial tree': 'Luchtpijp & bronchiën', 'Larynx': 'Strottenhoofd', 'Nose': 'Neus',
    'Kidney': 'Nier', 'Renal pelvis': 'Nierbekken', 'Hypophysis': 'Hypofyse', 'Parathyroid glands': 'Bijschildklieren',
    'Male genital system': 'Mannelijke geslachtsorganen', 'Peritoneal structures': 'Buikvlies',
    'Arterial system': 'Slagaders (arteriën)', 'Venous system': 'Aders (venen)', 'Heart': 'Hart',
    'Arteries of heart': 'Kransslagaders', 'Pulmonary arteries': 'Longslagaders', 'Systemic arteries': 'Lichaamsslagaders',
    'Cardiac veins': 'Hartvenen', 'Pulmonary veins': 'Longvenen', 'Systemic veins': 'Lichaamsvenen',
    'Central nervous system': 'Centraal zenuwstelsel', 'Peripheral nervous system': 'Perifeer zenuwstelsel',
    'Sense organs': 'Zintuigen', 'Brain': 'Hersenen', 'Meninges': 'Hersenvliezen', 'Spinal cord': 'Ruggenmerg',
    'Autonomic division of peripheral nervous system': 'Autonoom zenuwstelsel', 'Cranial nerves': 'Hersenzenuwen',
    'Ganglia': 'Ganglia', 'Spinal nerves': 'Spinale zenuwen', 'Roots of nerves': 'Zenuwwortels', 'Ear': 'Oor', 'Eye': 'Oog',
    'Brainstem': 'Hersenstam', 'Cerebellum': 'Kleine hersenen', 'Cerebrum': 'Grote hersenen',
    'Brachial plexus': 'Plexus brachialis', 'Lumbosacral plexus': 'Plexus lumbosacralis',
    'Cervical nerves': 'Cervicale zenuwen', 'Thoracic nerves': 'Thoracale zenuwen', 'Lumbar nerves': 'Lumbale zenuwen',
    'Primary lymphoid organs': 'Primaire lymfoïde organen', 'Secondary lymphoid organs': 'Secundaire lymfoïde organen',
    'Lymph nodes': 'Lymfeklieren', 'Thymus': 'Thymus', 'Pharyngeal lymphoid ring': 'Ring van Waldeyer',
    'Abdominal part of muscular system': 'Buik', 'Cervical part of muscular system': 'Hals',
    'Cranial part of muscular system': 'Hoofd', 'Dorsal part of muscular system': 'Rug',
    'Muscular system of lower limb': 'Been', 'Muscular system of upper limb': 'Arm',
    'Pelvic part of muscular system': 'Bekken', 'Thoracic part of muscular system': 'Borst',
    'Muscles of abdomen': 'Buikspieren', 'Infrahyoid muscles': 'Infrahyoïdale spieren', 'Suprahyoid muscles': 'Suprahyoïdale spieren',
    'Laryngeal muscles': 'Strottenhoofdspieren', 'Pharyngeal muscles': 'Keelspieren', 'Extra-ocular muscles': 'Oogspieren',
    'Masticatory muscles': 'Kauwspieren', 'Facial muscles': 'Mimische spieren', 'Muscles of tongue': 'Tongspieren',
    'Epaxial muscles': 'Diepe rugspieren', 'Hypaxial muscles of back': 'Oppervlakkige rugspieren',
    'Anterior compartment of arm': 'Bovenarm voorzijde', 'Posterior compartment of arm': 'Bovenarm achterzijde',
    'Anterior compartment of forearm': 'Onderarm voorzijde (flexoren)', 'Posterior compartment of forearm': 'Onderarm achterzijde (extensoren)',
    'Muscles of hand': 'Handspieren', 'Scapulohumeral muscles': 'Schouderspieren',
    'Anterior compartment of thigh': 'Bovenbeen voorzijde', 'Medial compartment of thigh': 'Bovenbeen mediaal (adductoren)',
    'Posterior compartment of thigh': 'Bovenbeen achterzijde (hamstrings)', 'Anterior compartment of leg': 'Onderbeen voorzijde',
    'Lateral compartment of leg': 'Onderbeen lateraal', 'Posterior compartment of leg': 'Onderbeen achterzijde (kuit)',
    'Superficial gluteal muscles': 'Bilspieren', 'Deep gluteal muscles': 'Diepe heupspieren', 'Iliopsoas muscle': 'Iliopsoas',
    'Muscles of foot': 'Voetspieren', 'Muscles of thorax': 'Borstspieren', 'Muscles of pelvis': 'Bekkenbodem',
}
GENERIC = {'Muscles of upper limb', 'Muscles of lower limb', 'Muscles of head', 'Muscles of neck', 'Muscles of pelvis',
           'Brain', 'Superficial muscles of head', 'Bones of thorax'}

def label_path(sid):
    """(group, sub) Dutch labels from the structure's group chain under its system."""
    chain = [a for a in reversed(ancestors(sid)) if S[a]['kind'] != 'system']
    names = [EN.get(a, {}).get('name', a) for a in chain]
    g = names[0] if names else ''
    rest = names[1:]
    while rest and rest[0] in GENERIC: rest = rest[1:]
    sub = rest[0] if rest else ''
    if sub in ('Heart', 'Arteries of heart', 'Cardiac veins'): g = 'Heart'   # the source files the heart under arteries
    return NL.get(g, g), NL.get(sub, sub)

# ---------- skeleton (206 bones as the Basis set) ----------
FINGERS = {'first': 'thumb', 'second': 'index finger', 'third': 'middle finger', 'fourth': 'ring finger', 'fifth': 'little finger'}
TOES = {'first': 'great toe', 'second': 'second toe', 'third': 'third toe', 'fourth': 'fourth toe', 'fifth': 'little toe'}
CRANIAL = {'frontal_bone', 'parietal_bone', 'temporal_bone', 'occipital_bone', 'sphenoid_bone', 'ethmoid_bone'}
FACIAL = {'nasal_bone', 'maxilla', 'zygomatic_bone', 'palatine_bone', 'lacrimal_bone', 'inferior_nasal_concha_bone', 'vomer', 'mandible'}
CARPALS = {'scaphoid_bone', 'lunate_bone', 'triquetrum_bone', 'pisiform_bone', 'trapezium_bone', 'trapezoid_bone', 'capitate_bone', 'hamate_bone'}
TARSALS = {'calcaneus', 'talus', 'navicular_bone', 'cuboid_bone', 'medial_cuneiform_bone', 'intermediate_cuneiform_bone', 'lateral_cuneiform_bone'}
BONE_REGION = {'head': 'Schedel & hoofd', 'spine': 'Wervelkolom', 'thorax': 'Borstkas', 'arm': 'Schouder & arm',
               'hand': 'Hand & pols', 'leg': 'Bekken & been', 'foot': 'Voet & enkel'}

def classify_bone(base):
    if base in CRANIAL: return 'head', 'Schedelbeenderen'
    if base in FACIAL: return 'head', 'Aangezichtsbeenderen'
    if base in ('incus', 'malleus', 'stapes'): return 'head', 'Gehoorbeentjes'
    if base == 'hyoid_bone': return 'head', 'Hals'
    if base.startswith(('atlas', 'axis', 'vertebra_c')): return 'spine', 'Halswervels'
    if base.startswith('vertebra_t'): return 'spine', 'Borstwervels'
    if base.startswith('vertebra_l'): return 'spine', 'Lendenwervels'
    if base in ('sacrum', 'coccyx'): return 'spine', 'Heiligbeen & stuitje'
    if base.endswith('_rib') and not base.startswith('costal'): return 'thorax', 'Ribben'
    if base == 'sternum': return 'thorax', 'Borstbeen'
    if base in ('clavicle', 'scapula'): return 'arm', 'Schoudergordel'
    if base in ('humerus', 'radius', 'ulna'): return 'arm', 'Boven- & onderarm'
    if base in CARPALS: return 'hand', 'Handwortelbeentjes'
    if base.endswith('metacarpal_bone'): return 'hand', 'Middenhandsbeentjes'
    if 'finger_of_hand' in base: return 'hand', 'Vingerkootjes'
    if base == 'hip_bone': return 'leg', 'Bekken'
    if base in ('femur', 'patella', 'tibia', 'fibula'): return 'leg', 'Boven- & onderbeen'
    if base in TARSALS: return 'foot', 'Voetwortelbeentjes'
    if base.endswith('metatarsal_bone'): return 'foot', 'Middenvoetsbeentjes'
    if 'finger_of_foot' in base: return 'foot', 'Teenkootjes'
    return None

def bone_name(base, raw):
    m = re.match(r'(distal|middle|proximal)_phalanx_of_(\w+?)_finger_of_(hand|foot)$', base)
    if m:
        pos, n, limb = m.groups()
        return f"{pos.capitalize()} phalanx of {(FINGERS if limb == 'hand' else TOES)[n]}"
    m = re.match(r'(\w+?)_(metacarpal|metatarsal)_bone$', base)
    if m:
        n, kind = m.groups()
        return f"{n.capitalize()} {kind} ({(FINGERS if kind == 'metacarpal' else TOES)[n]})"
    return {'hip_bone': 'Hip bone (os coxae)', 'sternum': 'Sternum', 'mandible': 'Mandible (lower jaw)',
            'maxilla': 'Maxilla (upper jaw)', 'clavicle': 'Clavicle (collarbone)', 'scapula': 'Scapula (shoulder blade)',
            'patella': 'Patella (kneecap)', 'incus': 'Incus (anvil)', 'malleus': 'Malleus (hammer)', 'stapes': 'Stapes (stirrup)',
            'inferior_nasal_concha_bone': 'Inferior nasal concha', 'zygomatic_bone': 'Zygomatic bone (cheekbone)',
            'calcaneus': 'Calcaneus (heel bone)', 'talus': 'Talus (ankle bone)', 'coccyx': 'Coccyx (tailbone)'}.get(base, raw)

BONE_DESC = {
    'Schedelbeenderen': 'Een van de 8 beenderen die de hersenschedel vormen.',
    'Aangezichtsbeenderen': 'Een van de 14 beenderen van het aangezicht.',
    'Gehoorbeentjes': 'Een van de 3 gehoorbeentjes per middenoor; de kleinste botten van het lichaam.',
    'Hals': 'Het enige bot dat met geen enkel ander bot articuleert; aanhechting van de tong.',
    'Halswervels': 'Een van de 7 halswervels (C1–C7).', 'Borstwervels': 'Een van de 12 borstwervels (T1–T12); elk draagt een ribpaar.',
    'Lendenwervels': 'Een van de 5 lendenwervels (L1–L5).', 'Heiligbeen & stuitje': 'Vergroeide wervels onderaan de wervelkolom.',
    'Ribben': '12 paar ribben: 1–7 echte, 8–10 valse, 11–12 zwevende ribben.',
    'Borstbeen': 'Manubrium, corpus en processus xiphoideus (telt als één bot).',
    'Schoudergordel': 'Verbindt de arm met de romp.', 'Boven- & onderarm': 'Pijpbeen van boven- of onderarm.',
    'Handwortelbeentjes': 'Een van de 8 handwortelbeentjes per hand.', 'Middenhandsbeentjes': 'Een van de 5 middenhandsbeentjes per hand.',
    'Vingerkootjes': 'Een van de 14 vingerkootjes per hand.', 'Bekken': 'Os ilium, ischii en pubis vergroeid; vormt met het sacrum het bekken.',
    'Boven- & onderbeen': 'Bot van bovenbeen, knie of onderbeen.', 'Voetwortelbeentjes': 'Een van de 7 voetwortelbeentjes per voet.',
    'Middenvoetsbeentjes': 'Een van de 5 middenvoetsbeentjes per voet.', 'Teenkootjes': 'Een van de 14 teenkootjes per voet.',
}

# ---------- curated Basis lists (English names as in the data; may name a group or a structure) ----------
CORE = {
 'visceral': """Tongue|Parotid gland|Submandibular gland|Sublingual gland|Soft palate|Nasopharynx|Oropharynx|Laryngopharynx|
  Oesophagus|Stomach|Duodenum|Jejunum|Vermiform appendix|Ascending colon|Transverse colon|Descending colon|Sigmoid colon|
  Liver|Gallbladder|Bile duct|Pancreas|Pancreatic duct|Lesser omentum|Trachea|Left main bronchus|Right main bronchus|Epiglottis|
  Superior lobe of left lung|Inferior lobe of left lung|Superior lobe of right lung|Middle lobe of right lung|Inferior lobe of right lung|
  Kidney|Renal pelvis|Ureter|Urinary bladder|Urethra|Thyroid gland|Suprarenal gland|Pineal gland|Hypophysis|Parathyroid glands|
  Testis|Epididymis|Ductus deferens|Seminal gland|Prostate|Corpus cavernosum of penis|Corpus spongiosum of penis""",
 'lymphoid': """Spleen|Thymus|Pharyngeal lymphoid ring""",
 'cardiovascular': """Left atrium|Right atrium|Left ventricle|Right ventricle|Right coronary artery|Left coronary artery|
  Anterior interventricular artery|Circumflex artery of heart|Coronary sinus|Great cardiac vein|
  Ascending aorta|Aortic arch|Thoracic aorta|Abdominal aorta|Brachiocephalic trunk|Left common carotid artery|Right common carotid artery|
  Internal carotid artery|External carotid artery|Left subclavian artery|Right subclavian artery|Vertebral artery|Basilar artery|
  Axillary artery|Brachial artery|Radial artery|Ulnar artery|Superficial palmar arch|Deep palmar arch|Internal thoracic artery|
  Coeliac trunk|Splenic artery|Common hepatic artery|Left gastric artery|Superior mesenteric artery|Inferior mesenteric artery|
  Left renal artery|Right renal artery|Common iliac artery|Internal iliac artery|External iliac artery|Femoral artery|Deep femoral artery|
  Popliteal artery|Anterior tibial artery|Posterior tibial artery|Fibular artery|Dorsalis pedis artery|
  Anterior cerebral artery|Posterior cerebral artery|
  Pulmonary trunk|Left pulmonary artery|Right pulmonary artery|Left superior pulmonary vein|Left inferior pulmonary vein|
  Right superior pulmonary vein|Right inferior pulmonary vein|
  Superior vena cava|Inferior vena cava (thoracic part)|Inferior vena cava (abdominal part)|Left brachiocephalic vein|Right brachiocephalic vein|
  Internal jugular vein|External jugular vein|Left subclavian vein|Right subclavian vein|Axillary vein|Cephalic vein|Basilic vein|
  Median cubital vein|Brachial veins|Hepatic portal vein|Splenic vein|Superior mesenteric vein|Inferior mesenteric vein|Hepatic veins|
  Left renal vein|Right renal vein|Common iliac vein|External iliac vein|Internal iliac vein|Femoral vein|Great saphenous vein|
  Small saphenous vein|Popliteal vein|Azygos vein|Hemi-azygos vein|Superior sagittal sinus|Transverse sinus|Sigmoid sinus|
  Cavernous sinus|Straight sinus""",
 'nervous': """Medulla oblongata|Pons|Midbrain|Cerebellum|Thalamus|Hypothalamus|Corpus callosum|Lateral ventricle|Third ventricle|
  Fourth ventricle|Hippocampus|Caudate nucleus|Putamen|Globus pallidus|Amygdaloid body|Optic chiasm|Fornix|
  Precentral gyrus|Postcentral gyrus|Superior frontal gyrus|Middle frontal gyrus|Superior temporal gyrus (Lateral part)|
  Middle temporal gyrus|Inferior temporal gyrus|Angular gyrus|Supramarginal gyrus|Precuneus|Cuneus|Lingual gyrus|Central sulcus|
  Falx cerebri|Tentorium cerebelli|Spinal cord|Cauda equina|
  Olfactory nerve (I)|Optic nerve (II)|Oculomotor nerve (III)|Trochlear nerve (IV)|Trigeminal nerve (V)|Abducens nerve (VI)|
  Facial nerve (VII)|Vestibulocochlear nerve (VIII)|Glossopharyngeal nerve (IX)|Vagus nerve (X)|Accessory nerve (XI)|Hypoglossal nerve (XII)|
  Sympathetic trunk|Intercostal nerves|Musculocutaneous nerve|Axillary nerve|Radial nerve|Median nerve|Ulnar nerve|Long thoracic nerve|
  Suprascapular nerve|Thoracodorsal nerve|Iliohypogastric nerve|Ilio-inguinal nerve|Genitofemoral nerve|Lateral femoral cutaneous nerve|
  Femoral nerve|Obturator nerve|Saphenous nerve|Sciatic nerve|Tibial nerve|Common fibular nerve|Deep fibular nerve|Superficial fibular nerve|
  Sural nerve|Pudendal nerve|Superior gluteal nerve|
  Cornea|Iris|Lens|Retina|Sclera|Vitreous body|Lacrimal gland|Lacrimal sac|Nasolacrimal duct|Tympanic membrane|Auditory tube|
  Anterior semicircular canal|Lateral semicircular canal|Posterior semicircular canal|Vestibule""",
 'muscular': """Temporalis muscle|Masseter|Lateral pterygoid muscle|Medial pterygoid muscle|Frontalis muscle|Occipitalis muscle|
  Orbicularis oculi|Orbicularis oris muscle|Bucinator|Zygomaticus major muscle|Platysma|Sternocleidomastoid muscle|Digastric muscle|
  Mylohyoid muscle|Sternohyoid muscle|Omohyoid muscle|Scalenus anterior muscle|Scalenus medius muscle|Scalenus posterior muscle|
  Superior rectus muscle|Inferior rectus muscle|Lateral rectus muscle|Medial rectus muscle|Superior oblique muscle|Inferior oblique muscle|
  Trapezius muscle|Latissimus dorsi muscle|Rhomboid major muscle|Rhomboid minor muscle|Levator scapulae|Erector spinae|Splenius capitis muscle|
  Pectoralis major muscle|Pectoralis minor muscle|Serratus anterior muscle|External intercostal muscles|Internal intercostal muscles|Diaphragm|
  Rectus abdominis muscle|External abdominal oblique muscle|Internal abdominal oblique muscle|Transversus abdominis muscle|
  Quadratus lumborum muscle|Psoas major|Iliacus muscle|Levator ani|
  Deltoid muscle|Supraspinatus muscle|Infraspinatus muscle|Teres minor muscle|Teres major muscle|Subscapularis muscle|
  Biceps brachii muscle|Brachialis muscle|Coracobrachialis muscle|Triceps brachii muscle|Anconeus muscle|Brachioradialis muscle|
  Pronator teres|Flexor carpi radialis|Palmaris longus muscle|Flexor carpi ulnaris|Flexor digitorum superficialis|Flexor digitorum profundus|
  Flexor pollicis longus|Pronator quadratus|Extensor carpi radialis longus|Extensor carpi radialis brevis|Extensor digitorum|
  Extensor carpi ulnaris|Supinator|Abductor pollicis longus|Extensor pollicis brevis|Extensor pollicis longus|Adductor pollicis|
  Gluteus maximus muscle|Gluteus medius muscle|Gluteus minimus muscle|Piriformis muscle|Tensor fasciae latae|Sartorius muscle|
  Rectus femoris muscle|Vastus lateralis muscle|Vastus medialis muscle|Vastus intermedius muscle|Gracilis muscle|Pectineus muscle|
  Adductor longus|Adductor brevis|Adductor magnus|Biceps femoris muscle|Semitendinosus muscle|Semimembranosus muscle|
  Tibialis anterior muscle|Extensor digitorum longus|Extensor hallucis longus|Fibularis longus muscle|Fibularis brevis muscle|
  Gastrocnemius muscle|Soleus muscle|Plantaris muscle|Popliteus muscle|Tibialis posterior muscle|Flexor digitorum longus|
  Flexor hallucis longus|Calcaneal tendon|Iliotibial tract""",
}
CORE = {k: [x.strip() for x in v.replace('\n', '').split('|') if x.strip()] for k, v in CORE.items()}

# Whole muscles that the source only has as separate heads/parts (no group)
SYNTH = {
    'Masseter': (['Deep part of masseter', 'Superficial part of masseter'], 'Musculus masseter'),
    'Lateral pterygoid muscle': (['Inferior head of lateral pterygoid muscle', 'Superior head of lateral pterygoid muscle'], 'Musculus pterygoideus lateralis'),
    'Orbicularis oculi': (['Orbital part of orbicularis oculi', 'Palpebral part of orbicularis oculi'], 'Musculus orbicularis oculi'),
    'Pronator teres': (['Deep head of pronator teres', 'Superficial head of pronator teres'], 'Musculus pronator teres'),
    'Flexor carpi ulnaris': (['Humeral head of flexor carpi ulnaris', 'Ulnar head of flexor carpi ulnaris'], 'Musculus flexor carpi ulnaris'),
    'Flexor digitorum superficialis': (['Humero-ulnar head of flexor digitorum superficialis', 'Radial head of flexor digitorum superficialis'], 'Musculus flexor digitorum superficialis'),
    'Extensor carpi ulnaris': (['Humeral head of extensor carpi ulnaris', 'Ulnar head of extensor carpi ulnaris'], 'Musculus extensor carpi ulnaris'),
    'Adductor pollicis': (['Oblique head of adductor pollicis', 'Transverse head of adductor pollicis'], 'Musculus adductor pollicis'),
    'Biceps femoris muscle': (['Long head of biceps femoris', 'Short head of biceps femoris'], 'Musculus biceps femoris'),
    'Gastrocnemius muscle': (['Lateral head of gastrocnemius', 'Medial head of gastrocnemius'], 'Musculus gastrocnemius'),
    'Parathyroid glands': (['Superior parathyroid gland', 'Inferior parathyroid gland'], 'Glandulae parathyroideae'),
}

# ---------- colours ----------
def color_for(sid):
    s = S[sid]; sys_ = s['system']; anc = ancestors(sid); name = EN.get(sid, {}).get('name', '').lower()
    if sys_ == 'skeletal':
        if 'teeth' in ' '.join(anc): return '#f6f2e6'
        if 'cartilage' in name or 'cartilage' in ' '.join(anc): return '#cfe1e8'
        return '#e9dfc8'
    if sys_ == 'muscular':
        if any(w in name for w in ('tendon', 'aponeurosis', 'linea alba', 'ligament', 'tract', 'ring', 'tarsus', 'trochlea')): return '#e6dccb'
        return '#b8483e'
    if sys_ == 'cardiovascular':
        a = ' '.join(anc)
        if 'cardiovascular.heart' in anc:
            if 'leaflet' in name: return '#ead7b8'
            if 'papillary' in name: return '#9c3a34'
            return '#b4453f' if 'left' in name else '#9a4a5a'
        if 'pulmonary_arteries' in a: return '#3f67c8'
        if 'pulmonary_veins' in a: return '#c9332e'
        if 'venous_system' in a or 'sinus' in name: return '#3f67c8'
        return '#c9332e'
    if sys_ == 'nervous':
        a = ' '.join(anc)
        if 'ventricle' in name or 'aqueduct' in name or 'choroid' in name: return '#62b3e3'
        if 'sense_organs' in a:
            for k, c in (('sclera', '#f4f1ea'), ('cornea', '#bfe4f2'), ('iris', '#4f7fa3'), ('lens', '#e6f1f5'), ('retina', '#d46a58'),
                         ('vitreous', '#d6eef7'), ('lacrimal', '#e2b07a'), ('nasolacrimal', '#e2b07a'), ('tympanic', '#e9c9b0')):
                if k in name: return c
            return '#e6d2bd'
        if 'meninges' in a: return '#c9b29b'
        if 'peripheral_nervous_system' in a: return '#f0cb45'
        if 'spinal_cord' in a or 'cauda' in name: return '#efe0bd'
        if 'white_matter' in sid or name in ('corpus callosum', 'fornix', 'anterior commissure', 'hippocampal commissure', 'septum pellucidum'): return '#f2ece0'
        if 'cerebellum' in a: return '#d7a69e'
        if 'brainstem' in a: return '#dcb3a6'
        if any(k in name for k in ('nucleus', 'thalamus', 'putamen', 'pallidus', 'amygdal', 'hippocampus', 'body', 'geniculate', 'habenula')): return '#c4917f'
        return '#e2bab2'
    if sys_ == 'lymphoid':
        if 'spleen' in name: return '#7d3550'
        if 'thymus' in name: return '#d9ad98'
        return '#86bd52'
    if sys_ == 'regions': return '#e0ad92'
    # visceral
    for k, c in (('liver', '#7d2e22'), ('gallbladder', '#4e8a3b'), ('bile', '#6b9a3c'), ('pancrea', '#e2b066'), ('lung', '#e8a2a0'),
                 ('trachea', '#e9d6c4'), ('bronch', '#e9d6c4'), ('epiglottis', '#e9d6c4'), ('kidney', '#8c3a2e'), ('renal', '#a0483a'),
                 ('cortex', '#8c3a2e'), ('pyramid', '#a65a48'), ('papillae', '#a65a48'), ('column', '#8c3a2e'), ('calic', '#e0c07a'),
                 ('ureter', '#e0c07a'), ('urethra', '#e0c07a'), ('bladder', '#d8a68c'), ('thyroid', '#a8463c'), ('parathyroid', '#d68a4a'),
                 ('suprarenal', '#e2a03e'), ('hypophysis', '#d28c7a'), ('pineal', '#d28c7a'), ('parotid', '#e2b07a'), ('submandibular', '#e2b07a'),
                 ('sublingual', '#e2b07a'), ('tongue', '#c8645a'), ('testis', '#ead0c2'), ('epididymis', '#d7a08a'), ('prostate', '#c78a70'),
                 ('ductus', '#e0c07a'), ('ejaculatory', '#e0c07a'), ('seminal', '#d7a08a'), ('penis', '#d39a8a'), ('glans', '#d39a8a'),
                 ('omentum', '#f0d27a'), ('meso', '#f0d27a'), ('taenia', '#e6c4a8'), ('colon', '#d38f72'), ('caec', '#d38f72'),
                 ('appendix', '#d38f72'), ('stomach', '#df9b85'), ('oesophagus', '#d98c7a'), ('duodenum', '#e0a48a'), ('jejunum', '#e0a48a'),
                 ('ileum', '#e0a48a'), ('pharynx', '#d48f80'), ('palate', '#d48f80'), ('uvula', '#d48f80'), ('gingiva', '#e09a90'),
                 ('mucosa', '#d98c8c')):
        if k in name: return c
    return '#d99a88'

# ---------- build parts (one per mesh-owning structure) ----------
parts, part_of_sid = [], {}
for s in man['structures']:
    if s['system'] not in SYS_IDS or not s.get('meshes') or excluded(s['id']): continue
    part_of_sid[s['id']] = len(parts)
    parts.append({'sys': s['system'], 'meshes': s['meshes'], 'color': color_for(s['id'])})
part_side = {part_of_sid[sid]: (S[sid].get('side') if S[sid].get('side') in ('left', 'right') else
                                ({'l': 'left', 'r': 'right'}.get(sid[-1]) if re.search(r'_(l|r)$', sid) else None))
             for sid in part_of_sid}

def descendant_parts(sid):
    out = [part_of_sid[sid]] if sid in part_of_sid else []
    for k in KIDS[sid]: out += descendant_parts(k)
    return out

def side_of(sid):
    s = S[sid]
    if s.get('side') in ('left', 'right'): return s['side']
    m = re.search(r'_(l|r)$', sid)
    return {'l': 'left', 'r': 'right'}.get(m.group(1)) if m else None

units = []
def add_unit(sid, sys_, name, la, side, group, sub, pidx, core, desc=None, quiz=True):
    units.append({'sys': sys_, 'name': name, 'la': la, 'side': side, 'group': group, 'sub': sub, 'parts': sorted(set(pidx)),
                  'core': core, 'quiz': quiz, **({'desc': desc} if desc else {})})

# Skeleton: Basis = the 206 bones (sub-parts merged), Alles adds teeth, cartilages, sesamoids, sinuses
MERGE_INTO = {'anterior_cells_of_ethmoid_bone': 'ethmoid_bone', 'middle_cells_of_ethmoid_bone': 'ethmoid_bone',
              'posterior_cells_of_ethmoid_bone': 'ethmoid_bone'}
bone_count = 0
for s in man['structures']:
    if s['system'] != 'skeletal' or s['id'] not in part_of_sid and s['id'] != 'skeletal.sternum': continue
    sid = s['id'].split('.', 1)[1]
    m = re.match(r'(.*)_(l|r)$', sid)
    base = m.group(1) if m else sid
    cls = classify_bone(base)
    raw = clean(EN.get(s['id'], {}).get('name', sid)); la = LA.get(s['id'], {}).get('name')
    if cls:
        region, grp = cls
        add_unit(s['id'], 'skeletal', bone_name(base, raw), la, side_of(s['id']), BONE_REGION[region], grp,
                 descendant_parts(s['id']), True, BONE_DESC[grp])
        bone_count += 1
    elif s['id'] in part_of_sid:
        g, sub = label_path(s['id'])
        tag = 'Tanden' if 'teeth' in ' '.join(ancestors(s['id'])) else ('Kraakbeen' if 'cartilage' in raw.lower() else 'Overig skelet')
        add_unit(s['id'], 'skeletal', raw, la, side_of(s['id']), 'Tanden, kraakbeen & overig', tag, [part_of_sid[s['id']]], False)
assert bone_count == 206, bone_count

# Other systems: every part is an Alles unit; Basis names mark structures/groups (and synth merges) as core
for sys_ in SYS_IDS:
    if sys_ == 'skeletal': continue
    core_names = set(CORE.get(sys_, []))
    found = Counter()
    by_name = defaultdict(list)          # (name, side) -> part index, for SYNTH
    # names that exist as a real structure win over a group with the same name
    struct_names = {clean(EN.get(x['id'], {}).get('name')) for x in man['structures']
                    if x['system'] == sys_ and x['id'] in part_of_sid
                    and not any(clean(EN.get(a, {}).get('name')) == clean(EN.get(x['id'], {}).get('name')) for a in ancestors(x['id']))}
    for s in man['structures']:
        if s['system'] != sys_: continue
        raw = EN.get(s['id'], {}).get('name')
        if s['kind'] == 'system': continue
        name = clean(raw)
        if s['kind'] == 'group' or excluded(s['id']):
            if s['kind'] == 'group' and name in core_names and name not in struct_names and not excluded(s['id']):
                dp = descendant_parts(s['id'])
                if dp:
                    g, sub = label_path(s['id'])
                    gside = side_of(s['id'])
                    # A side-less group whose pieces have sides (e.g. pectoralis major) becomes one unit per side
                    by_side = defaultdict(list)
                    sided = not gside and all(part_side[p] for p in dp)
                    for p in dp: by_side[part_side[p] if sided else gside].append(p)
                    for sd, pl in by_side.items():
                        add_unit(s['id'], sys_, name, LA.get(s['id'], {}).get('name'), sd, g, sub, pl, True)
                    found[name] += 1
            continue
        if s['id'] not in part_of_sid: continue
        g, sub = label_path(s['id'])
        is_core = name in core_names and not KIDS[s['id']] or name in core_names
        # a structure that also has a same-named group parent (e.g. "Trigeminal nerve (V)") stays Alles-only
        if is_core and any(clean(EN.get(a, {}).get('name')) == name and S[a]['kind'] == 'group' for a in ancestors(s['id'])):
            is_core = False
        if is_core: found[name] += 1
        by_name[(name, side_of(s['id']))].append(part_of_sid[s['id']])
        # Only the structure itself: children of nerves/vessels are branches, not parts of it
        add_unit(s['id'], sys_, name, LA.get(s['id'], {}).get('name'), side_of(s['id']), g, sub,
                 [part_of_sid[s['id']]], is_core, quiz=quizzable_name(name) and sys_ != 'regions')
    for whole, (pieces, la) in SYNTH.items():
        if whole not in core_names: continue
        for side in ('left', 'right', None):
            pidx = [p for piece in pieces for p in by_name.get((piece, side), [])]
            if not pidx: continue
            first = next(u for u in units if u['sys'] == sys_ and pidx[0] in u['parts'])
            add_unit(None, sys_, whole, la, side, first['group'], first['sub'], pidx, True)
            found[whole] += 1
    missing = [n for n in core_names if not found[n]]
    if missing: print('MISSING in', sys_, missing)

# A mesh may belong to at most one Basis unit: a Basis group (e.g. portal vein system) gives up
# the meshes that are Basis structures in their own right.
single = {p for u in units if u['core'] and len(u['parts']) == 1 for p in u['parts']}
for u in units:
    if u['core'] and len(u['parts']) > 1 and u['sys'] != 'skeletal':
        u['parts'] = [p for p in u['parts'] if p not in single]
units = [u for u in units if u['parts']]
owner = {}
for i, u in enumerate(units):
    if not u['core']: continue
    for p in u['parts']:
        if p in owner and units[owner[p]]['name'] != u['name']:
            print('OVERLAP', units[owner[p]]['name'], '<->', u['name'])
        owner[p] = i

# Regions (skin) are one silhouette, not separate units
units = [u for u in units if u['sys'] != 'regions']

# ---------- write files ----------
MAX_FILE_BYTES = 20 * 1024 * 1024
systems_out = []
for sid, label, on, opac in SYSTEMS:
    chunks = []
    for c in man['chunks']:
        if c['system'] != sid: continue
        f = os.path.join(src, 'std', c['files']['standard']['path'].replace('/', '_'))
        chunks.append({'meshStart': c['meshStart'], 'meshCount': c['meshCount'], 'glb': base64.b64encode(open(f, 'rb').read()).decode()})
    # Split big layers over several files (geo-<sys>.js, geo-<sys>-2.js, ...): Cloudflare caps assets at 25 MiB
    groups, size = [[]], 0
    for c in chunks:
        if groups[-1] and size + len(c['glb']) > MAX_FILE_BYTES: groups.append([]); size = 0
        groups[-1].append(c); size += len(c['glb'])
    for old in glob.glob(os.path.join(out, f'geo-{sid}-*.js')): os.remove(old)
    geo_bytes = 0
    for k, group in enumerate(groups, 1):
        fn = os.path.join(out, f'geo-{sid}.js' if k == 1 else f'geo-{sid}-{k}.js')
        with open(fn, 'w', encoding='utf8') as fh:
            fh.write('/* Z-Anatomy (from BodyParts3D), CC BY-SA 4.0. See README.md */\n')
            fh.write(f'window.ANATOMY_GEO && window.ANATOMY_GEO({json.dumps(sid)}, ')
            json.dump(group, fh, separators=(',', ':')); fh.write(f', {k}, {len(groups)});\n')
        geo_bytes += os.path.getsize(fn)
    n_core = sum(1 for u in units if u['sys'] == sid and u['core'])
    n_all = sum(1 for u in units if u['sys'] == sid and u['quiz'])
    systems_out.append({'id': sid, 'label': label, 'on': on, 'opacity': opac, 'core': n_core, 'all': n_all,
                        'kb': geo_bytes // 1024})
    print(f'{sid:15} basis {n_core:4}  alles {n_all:4}  {systems_out[-1]["kb"]} KB')

with open(os.path.join(out, 'catalog.js'), 'w', encoding='utf8') as fh:
    fh.write('/* Names: Z-Anatomy object names and TA2 (CC BY-SA 4.0). See README.md */\n')
    fh.write('window.ANATOMY = ')
    json.dump({'systems': systems_out, 'parts': parts, 'units': units}, fh, ensure_ascii=False, separators=(',', ':'))
    fh.write(';\n')
print('catalog', os.path.getsize(os.path.join(out, 'catalog.js')) // 1024, 'KB;', len(parts), 'parts;', len(units), 'units')
