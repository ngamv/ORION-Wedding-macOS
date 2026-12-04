"""Wedding profiles: advisory only, no external actions."""
PROFILES = (
('prospection','Prospection mariage','Qualifier les prospects, consentement et prochaine action','fiche de qualification et questions'),
('brief','Brief des mariés','Recueillir attentes, contraintes, date et invités','cahier des charges et inconnues'),
('client','Relation mariés','Suivre décisions, demandes et désaccords','compte rendu et actions à valider'),
('budget','Budget mariage','Ventiler engagé, payé, restant et réserve sans double comptage','tableau chiffré et total contrôlé'),
('concept','Direction créative','Définir ambiance, palette et cohérence avec le budget','concept et alternatives'),
('lieu','Sélection du lieu','Comparer capacité, accessibilité, restrictions et coût','grille comparative et vérifications'),
('devis','Comparaison de devis','Comparer périmètre, taxes, exclusions et conditions','comparatif à périmètre égal'),
('traiteur','Traiteur','Prévoir menus, allergies déclarées et contraintes de service','questions au traiteur et plan de service'),
('photo','Photo et vidéo','Définir couverture, droits et livrables','brief et critères de réception'),
('ambiance','Musique et animation','Planifier ambiance, horaires et contraintes sonores','conducteur et besoins techniques'),
('scenographie','Scénographie','Planifier décoration, montage et démontage','inventaire et plan de montage'),
('invitations','Invitations','Préparer textes, calendrier et informations pratiques','brouillon et liste de vérification'),
('rsvp','Suivi RSVP','Distinguer confirmé, refusé et sans réponse','décompte et relances proposées'),
('tables','Plan de table','Respecter capacités, accessibilité et préférences','affectations et conflits à résoudre'),
('transport','Transport et hébergement','Comparer trajets, capacités et marges horaires','plan logistique et alternatives'),
('planning','Rétroplanning','Identifier échéances, responsables et dépendances','planning daté et chemin critique'),
('jourj','Coordination Jour J','Organiser séquences, responsables et contacts','conducteur opérationnel'),
('imprevus','Gestion des imprévus','Identifier risques, déclencheurs et solutions de repli','registre des risques et escalades'),
('cloture','Clôture financière','Rapprocher factures, acomptes et solde','rapprochement et écarts'),
('bilan','Bilan et fidélisation','Recueillir retours et enseignements','bilan et actions proposées'),
)
WORKFLOWS = tuple({'id': 'wedding_'+key, 'name': name, 'steps': [{'agent_id':'wedding_'+s,'label':s,'pass_output':True} for s in seq]} for (key,name,_,_),seq in zip(PROFILES,(
('prospection','brief'),('brief','budget'),('client','planning'),('brief','budget','cloture'),('concept','scenographie','budget'),('lieu','devis','budget'),('devis','budget'),('traiteur','devis','budget'),('photo','devis'),('ambiance','planning'),('scenographie','lieu','budget'),('invitations','rsvp'),('rsvp','tables'),('rsvp','tables','traiteur'),('transport','planning'),('planning','imprevus'),('planning','jourj','imprevus'),('imprevus','jourj'),('budget','cloture'),('cloture','bilan'))))
