"""Scenario-driven, transparent GmS Buddy research-design guidance."""

import re


DOMAINS = {
    "clinical_trial": {
        "title": "Clinical trials and human research",
        "focus": "Evaluate treatment efficacy and safety in human participants.",
        "questions": [
            "What condition and patient population are being studied?",
            "What treatment or intervention is being evaluated?",
            "What is the comparator: standard care, placebo, or another treatment?",
            "What is the primary clinical endpoint and its measurement time?",
            "What follow-up duration is clinically appropriate?",
            "Is this an exploratory, confirmatory, observational, or interventional study?"
        ],
        "design": "Choose a justified clinical design: randomised controlled, pragmatic, non-inferiority, superiority, single-arm, cohort, or another suitable design. The choice depends on the research question, equipoise, feasibility and ethics.",
        "groups": [
            "Intervention group, if an interventional design is justified.",
            "Appropriate comparator or standard-of-care group, where ethical.",
            "Additional arms only when scientifically and clinically justified."
        ],
        "endpoints": [
            "Predefined primary clinical endpoint.",
            "Secondary efficacy endpoints.",
            "Adverse events and serious adverse events.",
            "Treatment adherence and discontinuation.",
            "Patient-reported outcomes where relevant."
        ],
        "experiments": [
            ("essential", "Clinical outcome assessment", "Use a predefined, validated endpoint and consistent assessment schedule."),
            ("essential", "Safety monitoring", "Define adverse-event collection, severity grading and escalation procedures."),
            ("recommended", "Quality-of-life assessment", "Use an appropriate validated patient-reported instrument when relevant."),
            ("optional", "Biomarker analysis", "Include only when it addresses a prespecified biological or predictive question.")
        ],
        "sampling": "Define the target population, recruitment setting, eligibility criteria, recruitment period, follow-up schedule and participant flow. Account for loss to follow-up in the sample-size plan.",
        "analysis": "Choose analysis according to the endpoint: survival analysis for time-to-event outcomes; regression or suitable generalised models for continuous, binary or count outcomes; intention-to-treat principles where appropriate. Prespecify missing-data and multiplicity handling.",
        "safety": "Human research requires ethics committee approval, informed consent, appropriate trial registration and regulatory compliance. Treatment allocation must be ethically justified; never withhold effective care without clinical equipoise."
    },
    "mouse": {
        "title": "Mouse experiments and preclinical animal research",
        "focus": "Evaluate biological effects, disease mechanisms or interventions in an appropriate mouse model.",
        "questions": [
            "Which mouse strain, sex, age and disease model are relevant?",
            "Is the model induced, genetically modified, spontaneous or a xenograft model?",
            "What intervention is being tested and by which route?",
            "What is the primary outcome and when will it be measured?",
            "Which tissues, blood samples or organs need assessment?",
            "What humane endpoints and monitoring procedures apply?"
        ],
        "design": "Use a justified in-vivo design with clearly defined eligibility, allocation, intervention schedule, outcome assessment and humane endpoints. Consider randomisation, allocation concealment and blinded outcome assessment.",
        "groups": [
            "Appropriate healthy or sham control, when relevant.",
            "Disease-model control.",
            "Vehicle control when the formulation requires it.",
            "Treatment group or justified dose-ranging groups.",
            "Reference-treatment group when scientifically appropriate."
        ],
        "endpoints": [
            "Prespecified primary disease or treatment outcome.",
            "Body weight and general condition.",
            "Survival or humane-endpoint outcomes where relevant.",
            "Blood and serum biochemical measurements.",
            "Relevant organ and tissue measurements.",
            "Histopathology and molecular markers when justified."
        ],
        "experiments": [
            ("essential", "Model validation", "Confirm that the selected model demonstrates the intended disease phenotype."),
            ("essential", "Primary efficacy measurement", "Use a predefined disease-specific endpoint."),
            ("recommended", "Histopathology", "Evaluate tissue-level changes with blinded scoring where feasible."),
            ("recommended", "Serum or tissue biomarkers", "Select markers linked to the proposed mechanism."),
            ("optional", "Molecular mechanism assays", "Use RT-qPCR, Western blot, immunohistochemistry or sequencing only when they answer a defined mechanistic question.")
        ],
        "sampling": "Define the animal as the experimental unit where appropriate, specify the sampling schedule, tissue collection and handling, and avoid treating multiple measurements from one animal as separate animals.",
        "analysis": "Use methods matching the endpoint and design: continuous-outcome models, categorical models, longitudinal models for repeated measurements, and survival methods for time-to-event outcomes. Check distributional assumptions and prespecify comparisons.",
        "safety": "Obtain institutional animal ethics approval before work begins. Apply the 3Rs, ARRIVE reporting principles, veterinary oversight, humane endpoints and appropriate welfare monitoring. Dose and procedure choices require model-specific scientific and ethical justification."
    },
    "animal": {
        "title": "Animal experiments and zoological research",
        "focus": "Study animal physiology, behaviour, health, development, distribution or diversity.",
        "questions": [
            "Which species and population are being studied?",
            "Is the work laboratory-based, observational or field-based?",
            "What is the main biological question?",
            "Which age, sex, life stage or habitat variables matter?",
            "What measurements or behavioural observations are required?",
            "Are permits, animal ethics approval or conservation permissions required?"
        ],
        "design": "Choose an observational, comparative, experimental, behavioural or field-sampling design appropriate to the question.",
        "groups": [
            "Define comparison populations, treatments or habitats.",
            "Include a suitable reference or control condition where justified.",
            "Avoid comparisons that confound species, location, season or life stage."
        ],
        "endpoints": [
            "Species identity and occurrence.",
            "Abundance and distribution.",
            "Morphological or physiological measurements.",
            "Behavioural endpoints.",
            "Growth, condition or reproductive measurements."
        ],
        "experiments": [
            ("essential", "Species identification", "Use validated taxonomic keys or molecular confirmation where necessary."),
            ("recommended", "Morphometric assessment", "Define landmarks, measurement units and observer consistency."),
            ("recommended", "Behavioural assessment", "Use predefined ethograms and observation periods."),
            ("optional", "Molecular identification", "Use DNA barcoding or targeted sequencing when morphology is insufficient.")
        ],
        "sampling": "Define the sampling frame, sampling unit, location, season, observation effort and inclusion criteria. Use suitable field or laboratory sampling methods and document permits.",
        "analysis": "Consider generalised linear models, mixed models, diversity metrics, occupancy or distribution models, and multivariate methods depending on the outcome and sampling design.",
        "safety": "Follow animal welfare, field safety, wildlife handling, collection permits and conservation requirements."
    },
    "cell_cancer": {
        "title": "Cell culture, cancer and molecular biology",
        "focus": "Investigate cellular responses, cytotoxicity, mechanisms and molecular changes.",
        "questions": [
            "Which cell line or primary-cell model is being used?",
            "Is the research focused on cytotoxicity, apoptosis, cell cycle, migration or mechanism?",
            "What compound, drug or nanoparticle is being investigated?",
            "Which normal or non-malignant comparator is appropriate?",
            "What is the primary cellular endpoint?",
            "Are dose-response and time-course investigations required?"
        ],
        "design": "Use a validated cell model, appropriate controls, justified concentration and exposure ranges, and a predefined primary endpoint. Include independent experiments and report cell authentication and contamination checks.",
        "groups": [
            "Untreated or baseline cells.",
            "Vehicle control where applicable.",
            "Intervention or concentration groups.",
            "Positive assay control where validated.",
            "Normal or non-malignant cell comparison when relevant."
        ],
        "endpoints": [
            "Cell viability or cytotoxicity.",
            "Apoptosis and necrosis.",
            "Cell-cycle distribution.",
            "Migration or invasion where relevant.",
            "DNA damage or oxidative stress.",
            "Expression of mechanism-related genes or proteins."
        ],
        "experiments": [
            ("essential", "Model and assay validation", "Confirm cell identity, contamination status and suitability of the primary assay."),
            ("essential", "Primary viability assay", "Use an appropriate validated assay such as MTT or resazurin, with interference controls."),
            ("recommended", "Apoptosis assessment", "Annexin V/PI or another validated method can distinguish cell-death patterns."),
            ("recommended", "Caspase analysis", "Caspase 3/7 or related assays can support an apoptosis mechanism."),
            ("recommended", "Cell-cycle analysis", "Flow cytometry can test whether treatment changes cell-cycle distribution."),
            ("optional", "DNA damage", "Comet assay or gamma-H2AX may be useful when genotoxicity is a specific hypothesis."),
            ("optional", "Molecular mechanism", "RT-qPCR, Western blot, immunostaining or targeted sequencing should test a defined mechanism."),
            ("optional", "Migration or invasion", "Use wound-healing or transwell approaches only when metastatic or motility behaviour is relevant.")
        ],
        "sampling": "Specify cell model, passage range, culture conditions, treatment schedule, assay timing and data quality checks. Check for compound or nanoparticle interference with optical and fluorescence assays.",
        "analysis": "Use dose-response modelling for concentration-response outcomes, suitable group-comparison methods for endpoint measurements, and appropriate time-course models. Adjust for multiple comparisons when needed.",
        "safety": "Follow institutional biosafety, chemical handling, cell-line authentication and waste-disposal procedures."
    },
    "microbiology": {
        "title": "Microbiology and bacterial research",
        "focus": "Study microbial growth, susceptibility, virulence, biofilms or genetic characteristics.",
        "questions": [
            "Which microorganism or strain is being studied?",
            "Is the question about antimicrobial activity, growth, biofilm or molecular identification?",
            "Which validated susceptibility or growth endpoint will be measured?",
            "Is a reference strain or quality-control strain available?",
            "Are resistance genes or other molecular markers relevant?"
        ],
        "design": "Select a validated microbiological study design with appropriate reference strains, quality controls, predefined endpoints and approved containment procedures.",
        "groups": [
            "Untreated or growth control.",
            "Appropriate vehicle or solvent control.",
            "Intervention or antimicrobial comparison groups.",
            "Reference antimicrobial control where appropriate."
        ],
        "endpoints": [
            "Growth or inhibition measurements.",
            "Minimum inhibitory concentration where appropriate.",
            "Minimum bactericidal concentration where justified.",
            "Biofilm formation or biomass.",
            "Resistance or virulence markers."
        ],
        "experiments": [
            ("essential", "Organism identification and quality control", "Verify strain identity and use suitable reference controls."),
            ("recommended", "Susceptibility testing", "Use a recognised validated method and interpret results within its scope."),
            ("recommended", "Growth or biofilm assessment", "Choose an assay matched to the biological question."),
            ("optional", "PCR or sequencing", "Investigate specific resistance, virulence or identity hypotheses.")
        ],
        "sampling": "Document strain provenance, culture conditions, inoculum standardisation, assay conditions and quality-control acceptance criteria.",
        "analysis": "Use suitable comparisons for growth and inhibition outcomes, concentration-response analysis when appropriate, and descriptive or inferential methods for molecular findings.",
        "safety": "Follow institutional biosafety approvals, organism-specific containment and antimicrobial-resistance handling requirements."
    },
    "genetics": {
        "title": "Genetics, genomics and population genetics",
        "focus": "Investigate genetic variation, genotype-phenotype relationships and population structure.",
        "questions": [
            "Is the study about SNPs, candidate genes, genome-wide variation or gene expression?",
            "Which species or human population is being studied?",
            "What is the phenotype or biological trait?",
            "Is the design case-control, cohort, family-based or population-based?",
            "Which genotyping or sequencing platform is available?",
            "Are ancestry, relatedness or population structure important?"
        ],
        "design": "Define the target population, sampling frame, phenotype definition, genetic assay, quality-control rules and prespecified genetic model. Consider ancestry and population structure.",
        "groups": [
            "Define phenotype or exposure groups if using a comparison design.",
            "Include appropriate reference populations or controls.",
            "Use population structure and relatedness information where required."
        ],
        "endpoints": [
            "Genotype and allele frequencies.",
            "Genetic diversity and heterozygosity.",
            "Variant quality and call rate.",
            "Association with predefined phenotypes.",
            "Population differentiation or structure."
        ],
        "experiments": [
            ("essential", "Genetic assay quality control", "Check sample identity, call rate, coverage and variant quality."),
            ("recommended", "Genotype validation", "Confirm important variants using an independent suitable method where justified."),
            ("recommended", "Population structure", "Evaluate ancestry, relatedness and stratification where relevant."),
            ("optional", "Targeted sequencing", "Use when the candidate region or variant requires further resolution."),
            ("optional", "Functional validation", "Use expression or functional assays when a causal mechanism is being investigated.")
        ],
        "sampling": "Define population eligibility, recruitment or collection sites, phenotype measurement, DNA quality and sample provenance. Prevent sample duplication and document exclusions.",
        "analysis": "Use allele/genotype frequency analysis, Hardy-Weinberg checks where appropriate, association models, correction for population structure and multiple testing, and diversity or differentiation metrics.",
        "safety": "Human genetic studies require consent, privacy protection, ethics approval and careful handling of identifiable genomic information."
    },
    "evolution": {
        "title": "Evolutionary biology and phylogenetics",
        "focus": "Investigate evolutionary relationships, adaptation, divergence and selection.",
        "questions": [
            "Which organisms or populations are being compared?",
            "Is the question about phylogeny, adaptation, selection or divergence?",
            "Will data be morphological, molecular or both?",
            "Which genes, loci or genome regions are available?",
            "Is the sampling geographically and taxonomically representative?"
        ],
        "design": "Define taxa or populations, sampling coverage, character selection, sequence quality and the evolutionary hypothesis before selecting analytical methods.",
        "groups": [
            "Define taxa, populations or lineages being compared.",
            "Select appropriate outgroups when constructing phylogenies.",
            "Include suitable reference sequences and metadata."
        ],
        "endpoints": [
            "Sequence variation and genetic distance.",
            "Phylogenetic relationships.",
            "Divergence and population structure.",
            "Selection or adaptation statistics where justified.",
            "Morphological character variation."
        ],
        "experiments": [
            ("essential", "Sequence or character quality control", "Check sequence quality, alignment and character definitions."),
            ("recommended", "Phylogenetic analysis", "Select a suitable evolutionary model and evaluate branch support."),
            ("recommended", "Genetic diversity analysis", "Quantify variation within and between populations."),
            ("optional", "Selection analysis", "Use only with an appropriate biological hypothesis and data quality.")
        ],
        "sampling": "Document taxa, geographic origin, voucher information, sample provenance and sequence accessions.",
        "analysis": "Consider phylogenetic reconstruction, genetic distance, haplotype analysis, population structure and selection tests according to the question.",
        "safety": "Follow collection permits, biodiversity regulations, biosecurity and data provenance requirements."
    },
    "ecology": {
        "title": "Ecology and biodiversity",
        "focus": "Study species communities, habitats, ecological patterns and environmental drivers.",
        "questions": [
            "Which ecosystem, habitat or geographical region is being studied?",
            "Which organisms or ecological communities are included?",
            "Is the study about richness, abundance, diversity, distribution or habitat effects?",
            "What are the sampling sites, seasons and sampling units?",
            "Which environmental variables will be measured?",
            "Is the study observational, experimental or comparative?"
        ],
        "design": "Use a defined spatial and temporal sampling design. Consider stratified, random, systematic or transect-based sampling according to habitat and research question.",
        "groups": [
            "Define habitat, site, treatment or season categories.",
            "Select reference and impacted sites where relevant.",
            "Ensure comparisons are not confounded by sampling effort."
        ],
        "endpoints": [
            "Species richness.",
            "Abundance and density.",
            "Shannon and Simpson diversity.",
            "Evenness and community composition.",
            "Habitat and environmental measurements."
        ],
        "experiments": [
            ("essential", "Standardised biodiversity sampling", "Define quadrat, transect, trap or survey effort consistently."),
            ("essential", "Species identification", "Use documented taxonomic identification and voucher records where appropriate."),
            ("recommended", "Environmental measurement", "Measure habitat and environmental variables linked to the hypothesis."),
            ("recommended", "Community composition", "Use multivariate community analysis where suitable."),
            ("optional", "DNA barcoding or metabarcoding", "Use when morphological identification is insufficient or community detection requires molecular methods.")
        ],
        "sampling": "Define site selection, sampling unit, area or volume, survey effort, season, replication across locations and species-identification procedures.",
        "analysis": "Consider richness and diversity indices, rarefaction, occupancy or abundance models, GLMs/GLMMs, ordination and PERMANOVA when assumptions and design permit.",
        "safety": "Obtain field permissions and collection permits. Minimise disturbance and follow conservation requirements."
    },
    "soil": {
        "title": "Soil ecology and soil biodiversity",
        "focus": "Study soil organisms, microbial communities and soil properties.",
        "questions": [
            "Which land use, soil type or ecosystem is being compared?",
            "Is the focus microbial diversity, soil fauna or soil properties?",
            "Which depth and sampling season are relevant?",
            "Will samples be analysed for nutrients, pH, organic carbon or contaminants?",
            "Are culture-based, microscopy or molecular methods available?"
        ],
        "design": "Use stratified or systematic site sampling with clearly defined depth, sample handling, land-use categories and environmental metadata.",
        "groups": [
            "Define land-use or habitat categories.",
            "Include suitable reference or minimally disturbed sites where relevant.",
            "Stratify by soil depth or season when these are part of the hypothesis."
        ],
        "endpoints": [
            "Soil pH, moisture and organic carbon.",
            "Nutrient and contaminant concentrations.",
            "Microbial richness and community composition.",
            "Earthworm, nematode or soil-fauna abundance.",
            "Soil enzyme activity where relevant."
        ],
        "experiments": [
            ("essential", "Standardised soil sampling", "Record depth, location, date, storage and sample handling."),
            ("recommended", "Soil physicochemical analysis", "Select pH, moisture, organic matter and nutrient measurements based on the question."),
            ("recommended", "Soil fauna assessment", "Use an appropriate extraction and identification approach."),
            ("optional", "Microbial sequencing", "Use amplicon sequencing or metagenomics when community composition is central."),
            ("optional", "Enzyme activity", "Select soil enzyme assays linked to nutrient cycling hypotheses.")
        ],
        "sampling": "Record GPS or site identifiers, soil depth, land use, season, moisture, storage conditions and laboratory processing. Avoid mixing samples unless compositing is part of the defined design.",
        "analysis": "Use diversity metrics, GLMs/GLMMs, multivariate community analysis, ordination and relationships between soil properties and biological endpoints.",
        "safety": "Follow safe soil handling, contamination precautions, chemical safety and local collection permissions."
    },
    "fish_toxicology": {
        "title": "Fish toxicology and aquatic environmental research",
        "focus": "Evaluate effects of contaminants on fish and aquatic systems.",
        "questions": [
            "Which fish species, life stage and source are involved?",
            "Which contaminant or mixture is being investigated?",
            "Is the study laboratory-based, field-based or an existing-data analysis?",
            "Is the focus acute toxicity, chronic effects, bioaccumulation or mechanism?",
            "Which water-quality variables will be monitored?",
            "Which primary endpoints and sampling tissues are relevant?"
        ],
        "design": "Choose a justified aquatic toxicity design with species-specific context, validated exposure and analytical methods, suitable controls and predefined endpoints. Use recognised guidance such as applicable OECD fish test guidelines where relevant.",
        "groups": [
            "Appropriate untreated or clean-water control.",
            "Vehicle control if a carrier is used.",
            "Exposure groups justified by literature, pilot evidence and regulatory guidance.",
            "Reference toxicant or analytical quality-control samples where appropriate."
        ],
        "endpoints": [
            "Survival and humane observations.",
            "Behaviour and swimming activity.",
            "Growth and body condition.",
            "Water quality and contaminant concentration.",
            "Tissue accumulation where relevant.",
            "Oxidative stress and biochemical biomarkers.",
            "Histopathology and molecular endpoints."
        ],
        "experiments": [
            ("essential", "Exposure verification", "Measure or verify contaminant concentration and relevant water-quality conditions."),
            ("essential", "Primary toxicity endpoint", "Predefine the endpoint appropriate to acute or chronic research."),
            ("recommended", "Behaviour and condition assessment", "Use standardised observations and scoring."),
            ("recommended", "Biochemical biomarkers", "Select oxidative-stress or physiological markers based on the contaminant hypothesis."),
            ("recommended", "Histopathology", "Use appropriate tissues and blinded evaluation where feasible."),
            ("optional", "Tissue accumulation", "Measure contaminant burden when bioaccumulation is a research objective."),
            ("optional", "Molecular endpoints", "Use targeted gene or protein assays only when they address a mechanism.")
        ],
        "sampling": "Record species, life stage, source, acclimation context, exposure verification, water temperature, pH, dissolved oxygen and other relevant water-quality measures. Document tissue collection and analytical quality control.",
        "analysis": "Use dose-response methods for concentration-response outcomes, survival methods for time-to-event endpoints, suitable models for continuous biomarkers and repeated observations, and appropriate multiplicity control.",
        "safety": "Require animal ethics and environmental approvals as applicable. Follow humane endpoints, aquatic animal welfare, chemical containment and hazardous-waste procedures. Do not infer safe concentrations from an unvalidated model."
    },
    "environment": {
        "title": "Environmental science and pollution research",
        "focus": "Study environmental contamination, exposure gradients and ecological or human-relevant impacts.",
        "questions": [
            "Which environmental medium is being studied: water, air, soil or sediment?",
            "Which pollutant or environmental stressor is relevant?",
            "Where are the sampling locations and reference sites?",
            "Is the study seasonal, spatial, observational or intervention-based?",
            "Which chemical, physical or biological endpoints are required?"
        ],
        "design": "Define impacted and reference locations, spatial coverage, sampling dates, environmental matrices and analytical quality-control procedures.",
        "groups": [
            "Reference or background locations.",
            "Potentially impacted locations.",
            "Spatial or seasonal categories where relevant."
        ],
        "endpoints": [
            "Pollutant concentration.",
            "Physicochemical environmental measurements.",
            "Spatial and temporal variation.",
            "Biological indicator responses.",
            "Risk or exposure indicators where justified."
        ],
        "experiments": [
            ("essential", "Environmental sampling plan", "Define locations, matrices, collection procedures and chain of custody."),
            ("essential", "Analytical quality control", "Use blanks, standards, calibration and suitable recovery checks."),
            ("recommended", "Biological indicators", "Include organisms or ecological endpoints when impacts are part of the question."),
            ("optional", "Spatial analysis", "Use GIS or spatial statistics when geographic patterns are important.")
        ],
        "sampling": "Use documented site selection, sample preservation, field blanks, duplicates where appropriate, chain of custody and laboratory quality control.",
        "analysis": "Consider descriptive summaries, regression, spatial analysis, multivariate methods and appropriate comparisons with reference locations.",
        "safety": "Follow environmental permits, hazardous-sample handling, chemical safety and local regulations."
    },
    "plant": {
        "title": "Plant biology and plant ecology",
        "focus": "Study plant growth, physiology, diversity, stress responses or environmental adaptation.",
        "questions": [
            "Which plant species, cultivar or population is studied?",
            "Is the question about growth, physiology, stress, ecology or genetics?",
            "Which treatment or environmental factor is being investigated?",
            "What are the primary growth or physiological endpoints?",
            "What is the growth stage and observation schedule?"
        ],
        "design": "Define the plant material, growth conditions, experimental or field layout, environmental controls and prespecified outcomes.",
        "groups": [
            "Untreated or baseline condition.",
            "Appropriate vehicle or treatment control.",
            "Treatment or environmental-condition groups.",
            "Reference cultivar or standard treatment when justified."
        ],
        "endpoints": [
            "Germination and survival.",
            "Plant height and biomass.",
            "Leaf area and chlorophyll.",
            "Physiological stress indicators.",
            "Yield and reproductive endpoints.",
            "Relevant gene-expression or metabolite measurements."
        ],
        "experiments": [
            ("essential", "Plant material verification", "Document species, cultivar, provenance and growth stage."),
            ("essential", "Primary growth or physiological endpoint", "Use standardised measurement procedures."),
            ("recommended", "Environmental monitoring", "Record light, temperature, moisture and relevant growth conditions."),
            ("optional", "Molecular or biochemical assays", "Use only when they test a defined mechanism.")
        ],
        "sampling": "Define plot or pot selection, soil or substrate, growth stage, treatment schedule and measurement timing.",
        "analysis": "Use suitable group comparisons, factorial models, longitudinal models or dose-response analysis according to the design.",
        "safety": "Follow chemical, greenhouse, field and plant pathogen handling requirements."
    }
}


KEYWORDS = {
    "clinical_trial": ["clinical trial", "patient", "patients", "clinical study", "human participant", "survival in cancer patients", "drug in patients"],
    "mouse": ["mouse", "mice", "murine", "xenograft", "animal model", "in vivo"],
    "fish_toxicology": ["fish toxicology", "fish toxicity", "zebrafish", "aquatic toxicity", "heavy metal in fish", "fish pollut"],
    "soil": ["soil biodiversity", "soil diversity", "soil microbi", "earthworm", "nematode", "soil fauna", "soil ecology"],
    "ecology": ["ecology", "biodiversity", "species richness", "species diversity", "habitat", "community composition", "ecological"],
    "evolution": ["evolution", "phylogen", "natural selection", "adaptation", "molecular evolution", "evolutionary"],
    "genetics": ["genetic", "genomics", "snp", "genotype", "allele", "dna sequencing", "population genetics", "variant"],
    "microbiology": ["bacteria", "bacterial", "microbiology", "antimicrobial", "antibiotic", "biofilm", "mic"],
    "cell_cancer": ["cancer cell", "cancer", "nanoparticle", "cell culture", "apoptosis", "caspase", "cytotoxicity", "cell line"],
    "animal": ["animal diversity", "zoology", "animal behaviour", "animal behavior", "wildlife", "morphology"],
    "environment": ["environment", "pollution", "contaminant", "water quality", "sediment", "pesticide", "heavy metal"],
    "plant": ["plant", "crop", "germination", "phytotoxicity", "plant diversity"]
}


def detect_domain(text, requested="auto"):
    if requested in DOMAINS:
        return requested, "researcher_selected"
    value = (text or "").lower()
    scores = {
        key: sum(1 for term in terms if term in value)
        for key, terms in KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "ecology", "uncertain_default"
    ranked = sorted(scores.values(), reverse=True)
    confidence = "keyword_supported" if ranked[0] > (ranked[1] if len(ranked) > 1 else 0) else "ambiguous"
    return best, confidence


def build_design(payload):
    scenario = str(payload.get("scenario", "")).strip()
    if len(scenario) < 12:
        raise ValueError("Please describe your research question in at least a few words.")

    requested = str(payload.get("domain", "auto"))
    domain, detection = detect_domain(scenario, requested)
    config = DOMAINS[domain]

    supplied = {
        key: str(payload.get(key, "")).strip()
        for key in ("model", "intervention", "primary_outcome", "study_setting", "additional_context")
    }

    questions = []
    for question in config["questions"]:
        low = question.lower()
        if "species" in low and supplied["model"]:
            continue
        if ("cell line" in low or "mouse strain" in low or "organism" in low) and supplied["model"]:
            continue
        if ("intervention" in low or "contaminant" in low or "treatment" in low) and supplied["intervention"]:
            continue
        if ("primary endpoint" in low or "primary outcome" in low) and supplied["primary_outcome"]:
            continue
        questions.append(question)

    experiments = [
        {"priority": p, "name": n, "reason": r}
        for p, n, r in config["experiments"]
    ]

    warnings = [
        "This is an initial, rule-based planning suggestion, not a validated protocol.",
        "No sample size has been calculated because the required design-specific inputs may not yet be available.",
        "Confirm the primary outcome, experimental unit, assumptions and analysis plan before collecting data."
    ]
    if detection == "uncertain_default":
        warnings.append("The research domain could not be confidently identified. Select the correct domain before relying on these suggestions.")
    elif detection == "ambiguous":
        warnings.append("Several research domains may fit this description. Confirm the domain and model.")

    if domain in ("clinical_trial", "mouse", "animal", "fish_toxicology"):
        warnings.append(config["safety"])

    plan = {
        "domain": domain,
        "domain_title": config["title"],
        "domain_detection": detection,
        "research_question": scenario,
        "research_focus": config["focus"],
        "provided_details": supplied,
        "proposed_design": config["design"],
        "suggested_groups": config["groups"],
        "primary_and_secondary_endpoints": config["endpoints"],
        "additional_experiments": experiments,
        "sampling_and_data_collection": config["sampling"],
        "statistical_analysis": config["analysis"],
        "sample_size_planning": {
            "status": "inputs_required",
            "message": "Use the Sample Size module after confirming the primary endpoint and design.",
            "required_inputs": [
                "Primary endpoint and target effect or precision",
                "Expected standard deviation, event rate or other appropriate variance information",
                "Number of groups and allocation ratio",
                "Alpha and desired power or confidence level",
                "Expected attrition or unusable samples",
                "Design-specific features such as clustering, repeated observations or time-to-event follow-up"
            ]
        },
        "clarifying_questions": questions,
        "important_warnings": warnings,
        "review_required": True
    }
    return plan



# GMS_BUDDY_SCENARIO_UPGRADE_V2
# Scenario-specific recommendations layered onto the existing 12-domain engine.

_base_build_design = build_design


def _unique_add(items, additions):
    existing = {
        item.get("name") if isinstance(item, dict) else str(item)
        for item in items
    }
    for item in additions:
        key = item.get("name") if isinstance(item, dict) else str(item)
        if key not in existing:
            items.append(item)
            existing.add(key)


def _experiment(priority, name, reason):
    return {
        "priority": priority,
        "name": name,
        "reason": reason
    }


def _detect_domain_v2(text, requested="auto"):
    if requested in DOMAINS:
        return requested, "researcher_selected"

    value = (text or "").lower()

    # Specific phrases receive more weight than broad words.
    scores = {}
    for domain, terms in KEYWORDS.items():
        score = 0
        for term in terms:
            if term in value:
                score += 2 + (2 * len(term.split())) + min(len(term) / 30, 1)
        scores[domain] = score

    # Additional specific research descriptions.
    specific = {
        "fish_toxicology": [
            "pesticide exposure in fish", "fish pesticide toxicity",
            "fish toxicology", "acute fish toxicity",
            "chronic fish toxicity", "zebrafish toxicity"
        ],
        "soil": [
            "soil biodiversity", "soil microbial diversity",
            "soil fauna", "soil nematode", "soil earthworm"
        ],
        "cell_cancer": [
            "nanoparticle against cancer", "nanoparticle anticancer",
            "cancer cell line", "breast cancer cells",
            "cellular apoptosis", "cancer cell cytotoxicity"
        ],
        "mouse": [
            "diabetic mice", "glucose uptake in mice",
            "drug treatment in mice", "mouse experiment",
            "mouse model", "mice model"
        ],
        "microbiology": [
            "antimicrobial activity", "minimum inhibitory concentration",
            "minimum bactericidal concentration", "bacterial biofilm"
        ],
        "genetics": [
            "snp variation", "genetic diversity", "population genetics",
            "genotype frequency", "allele frequency"
        ],
        "clinical_trial": [
            "clinical trial", "randomized clinical trial",
            "randomised clinical trial", "patients receiving treatment"
        ],
        "evolution": [
            "phylogenetic analysis", "molecular evolution",
            "natural selection", "evolutionary relationship"
        ],
        "ecology": [
            "species richness", "community ecology",
            "ecosystem biodiversity", "ecological succession"
        ],
        "environment": [
            "environmental pollution", "water contamination",
            "sediment contamination", "air pollution"
        ],
        "plant": [
            "plant growth experiment", "plant stress response",
            "crop growth", "seed germination"
        ],
        "animal": [
            "animal behaviour", "animal behavior",
            "animal diversity", "wildlife diversity",
            "animal morphology"
        ]
    }

    for domain, phrases in specific.items():
        for phrase in phrases:
            if phrase in value:
                scores[domain] = scores.get(domain, 0) + 8 + len(phrase.split())

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)

    if not ranked or ranked[0][1] == 0:
        return "ecology", "uncertain_default"

    best_domain, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0

    if best_score == second_score:
        return best_domain, "ambiguous"

    return best_domain, "keyword_supported"


def detect_domain(text, requested="auto"):
    return _detect_domain_v2(text, requested)


def _scenario_recommendations(domain, scenario, supplied):
    text = scenario.lower()

    result = {
        "design_details": [],
        "group_details": [],
        "endpoints": [],
        "experiments": [],
        "questions": [],
        "sampling_details": [],
        "analysis_details": [],
        "cautions": []
    }

    if domain == "cell_cancer":
        if any(term in text for term in [
            "nanoparticle", "nano particle", "nanomaterial",
            "nanocomposite", "nanoparticle-based"
        ]):
            result["design_details"] += [
                "Treat nanoparticle physicochemical characterisation as an important part of interpreting biological effects.",
                "Select a concentration range and exposure schedule using suitable preliminary evidence; do not assume that nominal concentration equals cellular exposure.",
                "Include controls for particle-related interference with colorimetric, fluorescence and absorbance-based assays."
            ]
            result["experiments"] += [
                _experiment(
                    "recommended",
                    "Nanoparticle size and distribution",
                    "DLS can estimate hydrodynamic size and polydispersity in a suitable dispersion; interpret results in the relevant medium."
                ),
                _experiment(
                    "recommended",
                    "Zeta potential",
                    "Characterise surface charge under clearly reported measurement conditions."
                ),
                _experiment(
                    "recommended",
                    "Particle morphology",
                    "TEM or SEM may be appropriate to examine particle shape and morphology."
                ),
                _experiment(
                    "recommended",
                    "Chemical and structural characterisation",
                    "FTIR, XRD or other material-specific techniques can help establish composition and structure when relevant."
                ),
                _experiment(
                    "recommended",
                    "Nanoparticle assay-interference controls",
                    "Check whether the material itself affects the signal in the selected viability, fluorescence or absorbance assay."
                )
            ]
            result["group_details"] += [
                "Consider a non-malignant cell comparator to evaluate whether the observed effect is selective.",
                "Use a validated positive cytotoxicity control where appropriate.",
                "Consider vehicle, carrier or dispersant controls when these are part of the formulation."
            ]
            result["questions"] += [
                "What is the nanoparticle composition, coating and intended biological mechanism?",
                "Has particle size, morphology, dispersion stability and surface charge been characterised?",
                "Could the nanoparticle interfere with the selected viability or fluorescence assay?"
            ]

        if any(term in text for term in [
            "glucose", "metabolic", "insulin resistance"
        ]):
            result["design_details"].append(
                "Clarify whether the primary question concerns cancer-cell metabolism, glucose transport or general cytotoxicity before selecting metabolic assays."
            )

        result["endpoints"] += [
            "A prespecified concentration-response measure such as IC50, when supported by an appropriate fitted model.",
            "Selectivity between malignant and non-malignant cell models, when both are included."
        ]

        result["experiments"] += [
            _experiment(
                "recommended",
                "Apoptosis confirmation",
                "Annexin V/PI, caspase activity or another validated orthogonal approach can help distinguish apoptosis from general loss of viability."
            ),
            _experiment(
                "optional",
                "DNA damage assessment",
                "Comet assay or gamma-H2AX can be considered when genotoxicity is part of the hypothesis."
            ),
            _experiment(
                "optional",
                "Mechanism-specific molecular analysis",
                "RT-qPCR, Western blot or immunostaining should target a defined pathway rather than screening unrelated markers."
            )
        ]

    elif domain == "mouse":
        if any(term in text for term in [
            "glucose uptake", "glucose absorption", "glucose transport",
            "glucose metabolism", "diabetic"
        ]):
            result["design_details"] += [
                "Define whether the primary objective is in-vivo glucose regulation, tissue-specific glucose uptake or an ex-vivo cellular transport mechanism.",
                "Specify the diabetic model and demonstrate that the intended disease phenotype is present before interpreting treatment effects.",
                "Choose the tissue of interest, such as skeletal muscle, adipose tissue or liver, according to the biological hypothesis.",
                "Distinguish glucose tolerance, insulin sensitivity and tissue glucose uptake; these outcomes are related but are not interchangeable."
            ]
            result["group_details"] += [
                "Healthy non-diabetic reference group, if scientifically relevant.",
                "Diabetic disease-model control.",
                "Diabetic vehicle control where a vehicle is used.",
                "Drug treatment group or justified dose groups.",
                "Reference antidiabetic treatment group when appropriate."
            ]
            result["endpoints"] += [
                "Glucose uptake in the prespecified tissue or cell preparation.",
                "Fasting blood glucose and insulin, when relevant.",
                "Glucose tolerance measurements when they address the research question.",
                "Insulin sensitivity measurements when specifically required.",
                "GLUT4 abundance or translocation in relevant tissues.",
                "Mechanism-related markers such as AMPK or AKT pathway activity when justified."
            ]
            result["experiments"] += [
                _experiment(
                    "essential",
                    "Primary glucose-uptake assessment",
                    "Select and validate a method appropriate to the target tissue, cells and in-vivo or ex-vivo design."
                ),
                _experiment(
                    "recommended",
                    "Glucose tolerance assessment",
                    "Consider this when systemic glucose handling is an important secondary objective."
                ),
                _experiment(
                    "recommended",
                    "Insulin sensitivity assessment",
                    "Use when insulin responsiveness is part of the biological hypothesis."
                ),
                _experiment(
                    "recommended",
                    "GLUT4 analysis",
                    "Assess transporter abundance or translocation in relevant tissues if the proposed mechanism involves glucose transport."
                ),
                _experiment(
                    "optional",
                    "AMPK and AKT pathway analysis",
                    "Use targeted protein or gene assays when a pathway-specific mechanism is being tested."
                )
            ]
            result["questions"] += [
                "Is glucose uptake being measured in vivo, in isolated tissue or in cultured cells?",
                "Which tissue is the main target: skeletal muscle, adipose tissue, liver or another tissue?",
                "Which diabetic model and drug are being investigated?",
                "Is the primary outcome tissue glucose uptake, fasting glucose, glucose tolerance or insulin sensitivity?"
            ]
            result["sampling_details"] += [
                "Prespecify fasting conditions, sampling times, tissue collection and assay timing.",
                "Record relevant metabolic context and the timing of drug administration relative to outcome measurements."
            ]

    elif domain == "fish_toxicology":
        result["design_details"] += [
            "Distinguish acute toxicity from chronic, sublethal, developmental or reproductive toxicity.",
            "Select species and life stage based on the research question and applicable guidance.",
            "Verify exposure concentrations analytically where feasible; nominal water concentrations may not represent actual exposure.",
            "Define water-quality acceptance criteria and humane endpoints before the study."
        ]
        result["group_details"] += [
            "Clean-water control.",
            "Vehicle control if a carrier or solvent is used.",
            "Exposure levels justified by applicable guidance, published evidence and preliminary range-finding.",
            "Reference toxicant or analytical quality-control material where appropriate."
        ]
        result["endpoints"] += [
            "Acute lethality or survival where an acute study is justified.",
            "Sublethal behaviour, swimming activity and feeding.",
            "Growth, condition and developmental endpoints.",
            "Oxidative stress and antioxidant biomarkers.",
            "Liver, gill, kidney or other tissue histopathology where justified.",
            "Contaminant concentration in water and tissue when exposure or bioaccumulation is a research objective."
        ]
        result["experiments"] += [
            _experiment(
                "essential",
                "Exposure and water-quality verification",
                "Document actual or verified exposure and relevant water conditions such as temperature, pH and dissolved oxygen."
            ),
            _experiment(
                "recommended",
                "Behavioural toxicity assessment",
                "Use predefined observation criteria and consistent assessment conditions."
            ),
            _experiment(
                "recommended",
                "Biochemical toxicity assessment",
                "Choose oxidative-stress, antioxidant or physiological biomarkers linked to the contaminant hypothesis."
            ),
            _experiment(
                "recommended",
                "Histopathological assessment",
                "Select relevant tissues and use blinded or standardised evaluation where feasible."
            ),
            _experiment(
                "optional",
                "Bioaccumulation assessment",
                "Measure tissue contaminant burden when internal exposure is a primary objective."
            )
        ]
        result["questions"] += [
            "Is the intended study acute, chronic, developmental or reproductive toxicity?",
            "Which pesticide formulation or active ingredient is being studied?",
            "Will exposure be measured analytically or estimated from nominal concentrations?",
            "Which fish species and life stage are suitable for the question?",
            "Are behavioural, biochemical, histological or bioaccumulation outcomes the main priority?"
        ]
        result["cautions"] += [
            "Exposure levels and study duration must be justified using applicable fish-welfare and aquatic-toxicity guidance. Do not use an unvalidated concentration as a safe or acceptable exposure."
        ]

    elif domain == "soil":
        result["design_details"] += [
            "Define the site as the sampling unit and specify how sites are selected within each land-use category.",
            "Set soil depth, sampling season, sample handling and laboratory processing before collection.",
            "Decide whether the study concerns microbial communities, soil fauna, soil properties or an integrated biodiversity assessment.",
            "Use a consistent sampling effort across land-use categories."
        ]
        result["endpoints"] += [
            "Bacterial and fungal community composition where relevant.",
            "Earthworm, nematode, arthropod or other soil-fauna richness and abundance.",
            "Soil organic matter, pH, moisture and nutrient status.",
            "Soil enzyme activities linked to nutrient cycling.",
            "Relationships between biodiversity and land-use or soil properties."
        ]
        result["experiments"] += [
            _experiment(
                "recommended",
                "Soil microbial community profiling",
                "16S rRNA or ITS amplicon profiling may be suitable for bacterial/archaeal or fungal community questions."
            ),
            _experiment(
                "recommended",
                "Soil-fauna extraction and identification",
                "Choose an extraction and identification method appropriate to the target fauna and soil type."
            ),
            _experiment(
                "optional",
                "Soil metagenomics",
                "Consider shotgun metagenomics when functional potential or broader community profiling is central and resources support it."
            ),
            _experiment(
                "recommended",
                "Soil physicochemical profiling",
                "Measure soil properties selected in advance as potential environmental drivers."
            )
        ]
        result["questions"] += [
            "Which land-use categories and ecosystems are being compared?",
            "Is the main biodiversity target bacteria, fungi, earthworms, nematodes, arthropods or the whole soil community?",
            "Which soil depths and seasons are relevant?",
            "Will the study use microscopy, culture-based identification, metabarcoding or metagenomics?",
            "Will soil properties such as pH, organic carbon, moisture and nutrients be measured?"
        ]
        result["sampling_details"] += [
            "Record site coordinates or identifiers, soil depth, date, land use and sample storage conditions.",
            "Document whether samples are individual or composited and preserve the original site-level sampling information."
        ]
        result["analysis_details"] += [
            "For community data, consider richness, Shannon diversity, ordination and suitable community-composition tests.",
            "Use constrained or multivariate analyses only when sampling structure and assumptions support them."
        ]

    elif domain == "genetics":
        result["design_details"] += [
            "Choose the genetic assay based on whether the objective is candidate-variant testing, population diversity, targeted sequencing or genome-wide discovery.",
            "Define variant and sample quality-control criteria before association or diversity analysis.",
            "Account for ancestry, population structure, relatedness and multiple testing where applicable."
        ]
        result["endpoints"] += [
            "SNP call rate, depth or genotype quality, as appropriate to the platform.",
            "Minor allele frequency and genotype distribution.",
            "Observed and expected heterozygosity.",
            "Population differentiation and genetic structure.",
            "Genotype-phenotype association where a suitable phenotype and design exist."
        ]
        result["experiments"] += [
            _experiment(
                "recommended",
                "SNP genotyping",
                "Use a suitable validated genotyping platform or targeted assay matched to the number and type of variants."
            ),
            _experiment(
                "recommended",
                "Targeted sequencing",
                "Use targeted sequencing when a candidate region requires deeper variant resolution."
            ),
            _experiment(
                "optional",
                "Genome-wide sequencing or genotyping",
                "Use when genome-wide discovery is justified by the question, sample design and available resources."
            ),
            _experiment(
                "recommended",
                "Population structure analysis",
                "Use PCA, ancestry or relatedness approaches where the population and study design require them."
            ),
            _experiment(
                "optional",
                "Independent variant validation",
                "Consider an orthogonal genotyping or sequencing method for important findings."
            )
        ]
        result["questions"] += [
            "Is the goal population diversity, candidate SNP analysis, genotype-phenotype association or genome-wide discovery?",
            "Which species and population are being sampled?",
            "Which genotyping or sequencing platform is available?",
            "Are phenotype data available for association analysis?",
            "Are individuals related or drawn from multiple geographic populations?"
        ]
        result["analysis_details"] += [
            "For population diversity, consider allele frequencies, heterozygosity, F-statistics and genetic distance where appropriate.",
            "For association studies, account for population structure, relatedness, model assumptions and multiple testing.",
            "Hardy-Weinberg assessment is context-dependent and should not be applied uncritically to structured or selected populations."
        ]

    elif domain == "microbiology":
        result["design_details"] += [
            "Identify the organism and its biosafety requirements before selecting a study method.",
            "Distinguish antimicrobial susceptibility, bactericidal activity, growth kinetics, biofilm effects and molecular resistance questions.",
            "Use recognised susceptibility-testing standards and appropriate quality-control strains."
        ]
        result["endpoints"] += [
            "MIC using a recognised method where appropriate.",
            "MBC when bactericidal activity is a defined objective.",
            "Growth inhibition or growth kinetics.",
            "Biofilm formation or biofilm-associated biomass or viability.",
            "Relevant resistance or virulence markers when supported by a specific hypothesis."
        ]
        result["experiments"] += [
            _experiment(
                "recommended",
                "Standardised antimicrobial susceptibility assessment",
                "Choose a recognised method such as broth microdilution or disk diffusion and interpret results within the method's validated scope."
            ),
            _experiment(
                "recommended",
                "MBC assessment",
                "Consider when distinguishing bacteriostatic from bactericidal effects is important."
            ),
            _experiment(
                "recommended",
                "Biofilm assessment",
                "Use a validated biofilm endpoint when biofilm formation or disruption is part of the research question."
            ),
            _experiment(
                "optional",
                "Growth-kinetic assessment",
                "Consider time-course growth measurements when the timing or pattern of inhibition matters."
            ),
            _experiment(
                "optional",
                "Resistance-gene investigation",
                "Use targeted PCR or sequencing only when specific resistance determinants are relevant."
            )
        ]
        result["questions"] += [
            "Which bacterial species or strain is being studied?",
            "Is the primary objective MIC, MBC, growth inhibition, biofilm activity or resistance profiling?",
            "Is a recognised reference strain or susceptibility quality-control strain available?",
            "Is the compound a purified substance, formulation or mixture?",
            "Are resistance or virulence genes part of the research hypothesis?"
        ]

    elif domain == "clinical_trial":
        result["design_details"] += [
            "Define the clinical question using population, intervention, comparator and outcome.",
            "Choose superiority, non-inferiority, equivalence or exploratory objectives before selecting the design.",
            "Prespecify eligibility, randomisation, allocation concealment, blinding and follow-up where applicable.",
            "Define safety monitoring and the handling of missing outcomes before recruitment."
        ]
        result["endpoints"] += [
            "Clinically meaningful primary endpoint and assessment time.",
            "Treatment-related adverse events and serious adverse events.",
            "Patient-reported outcomes where validated and relevant."
        ]
        result["questions"] += [
            "Is the intended study interventional or observational?",
            "What is the primary clinical endpoint and clinically meaningful difference?",
            "What is the standard-of-care comparator?",
            "What follow-up duration is justified?",
            "Has the study received appropriate ethics and regulatory review?"
        ]

    elif domain == "ecology":
        result["design_details"] += [
            "Define spatial sampling units, survey effort, season and the target ecological community.",
            "Select random, stratified, systematic or transect-based sampling according to habitat and accessibility.",
            "Consider detection probability when absence cannot be reliably distinguished from non-detection."
        ]
        result["experiments"] += [
            _experiment(
                "recommended",
                "Habitat and environmental assessment",
                "Measure environmental variables that are directly linked to the ecological hypothesis."
            ),
            _experiment(
                "optional",
                "Occupancy or detection analysis",
                "Consider when species detection is imperfect and repeated surveys are available."
            )
        ]

    elif domain == "evolution":
        result["design_details"] += [
            "Define the evolutionary hypothesis and taxonomic or population sampling frame.",
            "Select molecular or morphological characters suitable for the evolutionary timescale.",
            "Document reference sequences, voucher specimens and provenance."
        ]
        result["experiments"] += [
            _experiment(
                "recommended",
                "Phylogenetic reconstruction",
                "Select an appropriate model and assess branch support using a method suitable for the data."
            ),
            _experiment(
                "optional",
                "Selection or adaptation analysis",
                "Use only when the evolutionary hypothesis and data support the selected test."
            )
        ]

    elif domain == "animal":
        result["design_details"] += [
            "Define species, population, habitat, season and observation or capture effort.",
            "Use validated identification procedures and document uncertainty in species identification.",
            "Choose observational, comparative or experimental methods according to the biological question."
        ]

    elif domain == "environment":
        result["design_details"] += [
            "Define environmental matrices, reference sites, spatial gradients and sampling dates.",
            "Specify analytical detection limits, calibration and quality-control procedures.",
            "Consider seasonal variation and environmental covariates when interpreting contaminant measurements."
        ]

    elif domain == "plant":
        result["design_details"] += [
            "Define species or cultivar, growth stage, growing conditions and environmental variables.",
            "Choose field or controlled-environment design according to the research question.",
            "Prespecify the main growth, physiological or reproductive endpoint."
        ]

    return result


def build_design(payload):
    if not isinstance(payload, dict):
        raise ValueError("Research-design input must be an object.")

    scenario = str(payload.get("scenario", "")).strip()
    if len(scenario) < 12:
        raise ValueError("Please describe your research question in at least a few words.")

    requested = str(payload.get("domain", "auto"))
    domain, detection = _detect_domain_v2(scenario, requested)

    # Rebuild with the improved domain choice when the original engine
    # would otherwise have selected a less specific domain.
    selected_payload = dict(payload)
    selected_payload["domain"] = domain
    plan = _base_build_design(selected_payload)

    config = DOMAINS[domain]
    supplied = plan["provided_details"]

    extra = _scenario_recommendations(domain, scenario, supplied)

    plan["domain"] = domain
    plan["domain_title"] = config["title"]
    plan["title"] = config["title"] + " — Research Design"
    plan["domain_detection"] = detection

    plan["proposed_design"] += " " + " ".join(extra["design_details"])

    _unique_add(plan["suggested_groups"], extra["group_details"])
    _unique_add(plan["primary_and_secondary_endpoints"], extra["endpoints"])
    _unique_add(plan["additional_experiments"], extra["experiments"])
    _unique_add(plan["clarifying_questions"], extra["questions"])

    plan["sampling_and_data_collection"] += " " + " ".join(extra["sampling_details"])
    plan["statistical_analysis"] += " " + " ".join(extra["analysis_details"])

    plan["scenario_specific_recommendations"] = {
        "design_details": extra["design_details"],
        "group_details": extra["group_details"],
        "endpoints": extra["endpoints"],
        "additional_experiments": extra["experiments"],
        "sampling_details": extra["sampling_details"],
        "analysis_details": extra["analysis_details"],
        "cautions": extra["cautions"]
    }

    # Remove stale domain-ambiguity warnings and replace them with
    # warnings based on the improved detection result.
    plan["important_warnings"] = [
        warning for warning in plan["important_warnings"]
        if "research domain" not in warning.lower()
        and "research domains" not in warning.lower()
    ]

    if detection == "uncertain_default":
        plan["important_warnings"].append(
            "The research domain could not be confidently identified. Select the correct domain before relying on these suggestions."
        )
    elif detection == "ambiguous":
        plan["important_warnings"].append(
            "The description may fit more than one research domain. Confirm the intended domain before relying on the recommendations."
        )

    _unique_add(plan["important_warnings"], extra["cautions"])

    plan["review_required"] = True
    return plan


# GMS_BUDDY_FISH_TOXICOLOGY_PRIORITY_FIX_V1
# Give fish-toxicology scenarios priority over broad environmental keywords.

_gms_detect_domain_before_fish_fix = detect_domain

def detect_domain(text, requested="auto"):
    value = str(text or "").lower()

    if requested and requested != "auto":
        return _gms_detect_domain_before_fish_fix(text, requested)

    fish_terms = (
        "fish", "fishes", "zebrafish", "freshwater fish",
        "marine fish", "aquatic animal", "aquatic organism"
    )

    toxicity_terms = (
        "toxicology", "toxicity", "toxic", "pesticide",
        "pollutant", "contaminant", "heavy metal",
        "exposure", "acute", "chronic", "oxidative stress",
        "bioaccumulation", "histopathology"
    )

    has_fish = any(term in value for term in fish_terms)
    has_toxicity = any(term in value for term in toxicity_terms)

    if has_fish and has_toxicity:
        return "fish_toxicology", "keyword_supported"

    return _gms_detect_domain_before_fish_fix(text, requested)



# GMS_BUDDY_FISH_BUILD_DESIGN_PRIORITY_V2
# Apply fish-toxicology classification before the complete design engine runs.

_gms_build_design_before_fish_priority_v2 = build_design

def build_design(payload):
    if not isinstance(payload, dict):
        return _gms_build_design_before_fish_priority_v2(payload)

    updated_payload = dict(payload)
    scenario = str(updated_payload.get("scenario", "")).lower()
    requested_domain = str(updated_payload.get("domain", "auto")).lower()

    fish_terms = (
        "fish", "fishes", "zebrafish",
        "freshwater fish", "marine fish",
        "aquatic animal", "aquatic organism"
    )

    toxicity_terms = (
        "toxicology", "toxicity", "toxic",
        "pesticide", "pollutant", "contaminant",
        "heavy metal", "exposure", "acute",
        "chronic", "oxidative stress",
        "bioaccumulation", "histopathology"
    )

    has_fish = any(term in scenario for term in fish_terms)
    has_toxicity = any(term in scenario for term in toxicity_terms)

    if requested_domain in ("", "auto", "environment", "ecology"):
        if has_fish and has_toxicity:
            updated_payload["domain"] = "fish_toxicology"

    return _gms_build_design_before_fish_priority_v2(updated_payload)



# GMS_BUDDY_ANIMAL_BIRD_DIVERSITY_V1
# Dedicated ecology-based study design for animal and bird diversity.

_gms_build_design_before_diversity_v1 = build_design

def build_design(payload):
    if not isinstance(payload, dict):
        return _gms_build_design_before_diversity_v1(payload)

    updated_payload = dict(payload)

    scenario_parts = [
        updated_payload.get("scenario", ""),
        updated_payload.get("research_question", ""),
        updated_payload.get("research_focus", ""),
        updated_payload.get("context", ""),
        updated_payload.get("setting", ""),
    ]
    scenario = " ".join(str(x or "") for x in scenario_parts).lower()

    requested = str(updated_payload.get("domain", "auto") or "auto").lower()

    bird_terms = (
        "bird diversity", "avian diversity", "bird species",
        "bird community", "bird communities", "bird population",
        "bird populations", "ornithology", "waterbird",
        "waterbirds", "shorebird", "shorebirds",
        "raptor diversity", "raptor species",
        "forest birds", "grassland birds",
        "breeding birds", "migratory birds",
        "bird richness", "bird abundance"
    )

    animal_terms = (
        "animal diversity", "faunal diversity", "fauna diversity",
        "animal species richness", "animal community",
        "animal communities", "mammal diversity",
        "mammalian diversity", "reptile diversity",
        "amphibian diversity", "invertebrate diversity",
        "vertebrate diversity", "herpetofauna",
        "arthropod diversity", "butterfly diversity",
        "pollinator diversity", "wildlife diversity",
        "wildlife survey", "species richness",
        "species composition", "species abundance"
    )

    bird_requested = requested in (
        "bird_diversity", "avian_diversity", "birds"
    )
    animal_requested = requested in (
        "animal_diversity", "faunal_diversity", "wildlife_diversity"
    )

    diversity_context = any(
        term in scenario
        for term in (
            "diversity", "species richness", "species composition",
            "species abundance", "community structure",
            "biodiversity", "fauna", "wildlife survey"
        )
    )

    target = None

    # Fish toxicology must remain handled by the existing fish pathway.
    fish_context = any(
        term in scenario
        for term in ("fish", "fishes", "zebrafish")
    )
    fish_toxicity = any(
        term in scenario
        for term in (
            "toxicology", "toxicity", "toxic", "pesticide",
            "pollutant", "contaminant", "heavy metal",
            "bioaccumulation"
        )
    )

    if fish_context and fish_toxicity and requested == "auto":
        return _gms_build_design_before_diversity_v1(payload)

    if bird_requested or any(term in scenario for term in bird_terms):
        target = "bird_diversity"
    elif animal_requested or (
        diversity_context and any(
            term in scenario for term in animal_terms
        )
    ):
        target = "animal_diversity"

    if target is None:
        return _gms_build_design_before_diversity_v1(payload)

    # Use the existing ecology engine as the foundation so the new
    # pathways do not require changes to the domain configuration.
    engine_payload = dict(updated_payload)
    engine_payload["domain"] = "ecology"

    plan = _gms_build_design_before_diversity_v1(engine_payload)

    if not isinstance(plan, dict):
        raise ValueError("The existing ecology design engine returned an unexpected result.")

    if target == "bird_diversity":
        title = "Bird Diversity and Avian Ecology"

        design = (
            "Conduct a comparative field-based bird diversity study. "
            "Define the study area, habitat types, survey seasons and "
            "sampling units before fieldwork. Select a suitable combination "
            "of fixed-radius or distance-based point counts, line transects, "
            "standardised timed surveys, passive acoustic monitoring or "
            "other validated methods according to habitat, target species "
            "and survey objectives. Record species identity, counts, "
            "detection conditions, survey duration, observer, date, time, "
            "weather and habitat characteristics. Repeat surveys across "
            "appropriate sites and seasons to account for imperfect detection."
        )

        endpoints = [
            "Bird species richness",
            "Bird abundance and encounter rates",
            "Species composition and community structure",
            "Shannon and Simpson diversity indices where appropriate",
            "Evenness and dominance",
            "Occupancy or detection probability when repeated detection surveys support estimation",
            "Habitat association and seasonal variation",
            "Threatened, endemic, migratory or conservation-priority species records"
        ]

        experiments = [
            ("Essential", "Standardised bird point counts or transects",
             "Provides repeatable species and abundance observations across defined sampling units."),
            ("Essential", "Habitat and vegetation assessment",
             "Measures habitat structure and environmental features that may explain bird-community differences."),
            ("Essential", "Survey effort and detection-condition recording",
             "Documents duration, observer, weather, time and visibility so differences in detectability can be evaluated."),
            ("Recommended", "Seasonal or repeated bird surveys",
             "Captures temporal variation and improves interpretation of species occurrence."),
            ("Recommended", "Acoustic monitoring and call identification",
             "Can supplement visual surveys, especially for cryptic, nocturnal or difficult-to-observe species."),
            ("Recommended", "Occupancy and detection-probability analysis",
             "Separates estimated occurrence from the probability of detecting a species when repeated surveys are available."),
            ("Optional", "Nest, breeding and reproductive observations",
             "Useful when the research question concerns breeding ecology or reproductive habitat."),
            ("Optional", "Bird movement or migration assessment",
             "Useful for movement and connectivity questions when appropriate tracking or observation methods are available.")
        ]

        sampling = (
            "Stratify sampling by habitat, elevation, land use or other "
            "relevant environmental gradients. Select survey locations "
            "using a documented sampling framework. Standardise point "
            "spacing, transect length, survey duration, time of day and "
            "season where possible. Avoid double-counting individuals. "
            "Record non-detections and survey conditions. Choose point "
            "counts, transects or acoustic methods according to habitat "
            "and target taxa; no single method is appropriate for every bird study."
        )

        statistics = (
            "Summarise richness, abundance, diversity and evenness. "
            "Use rarefaction or coverage-based comparisons when sampling "
            "effort differs. Use community-composition methods such as "
            "ordination and PERMANOVA only after checking their assumptions "
            "and the sampling design. Consider GLMs or GLMMs for count or "
            "occurrence outcomes, with suitable distributions and design "
            "terms. Use occupancy models when repeated detection data are "
            "available. Account for spatial and temporal structure."
        )

        questions = [
            "Which bird groups or habitats are you studying?",
            "Which locations or habitat types will you compare?",
            "Will surveys be conducted in one season or across multiple seasons?",
            "Are you planning point counts, line transects, acoustic surveys or another method?",
            "Is your main outcome species richness, abundance, community composition or conservation status?"
        ]

    else:
        title = "Animal Diversity and Faunal Ecology"

        design = (
            "Conduct a field-based animal diversity survey matched to the "
            "target taxa and habitats. Define the study area, habitat "
            "categories, sampling units, survey period and taxonomic scope. "
            "Select suitable methods such as line transects, quadrats, "
            "camera traps, pitfall traps, visual encounter surveys, "
            "standardised searches, aquatic sampling or other taxon-specific "
            "methods. Record species identity, abundance or encounter "
            "frequency, sampling effort, location, date, environmental "
            "conditions and habitat characteristics. Use more than one "
            "method when necessary to address taxa with different detection "
            "probabilities."
        )

        endpoints = [
            "Animal species richness",
            "Species abundance or encounter frequency",
            "Faunal community composition",
            "Shannon and Simpson diversity indices where appropriate",
            "Species evenness and dominance",
            "Taxonomic and functional diversity where trait data are available",
            "Habitat associations and distribution patterns",
            "Endemic, threatened, invasive or conservation-priority species records"
        ]

        experiments = [
            ("Essential", "Taxon-appropriate field survey",
             "Provides documented animal occurrence and abundance observations using a method suited to the target organisms."),
            ("Essential", "Habitat and environmental assessment",
             "Measures habitat characteristics that may explain differences in animal communities."),
            ("Essential", "Standardised sampling-effort documentation",
             "Makes survey effort transparent and supports fair comparisons between locations."),
            ("Recommended", "Camera-trap surveys",
             "Useful for many medium- and large-bodied, elusive or nocturnal animals."),
            ("Recommended", "Line transects or quadrat sampling",
             "Useful for suitable visible, sessile, slow-moving or ground-associated taxa."),
            ("Recommended", "Pitfall or targeted invertebrate sampling",
             "Useful for selected ground-dwelling invertebrates when sampling design and permits allow."),
            ("Recommended", "Taxonomic verification and reference collection",
             "Improves identification reliability; use non-destructive documentation where possible."),
            ("Optional", "Environmental DNA or metabarcoding",
             "May detect otherwise difficult-to-observe taxa, but requires validated sampling, reference databases and contamination controls."),
            ("Optional", "Functional trait analysis",
             "Can reveal changes in ecological roles beyond changes in species counts.")
        ]

        sampling = (
            "Choose sampling methods according to the organisms being "
            "studied. Stratify sites by habitat or environmental gradient "
            "where appropriate. Define sampling-unit size, survey duration, "
            "trap effort and timing in advance. Record non-detections, "
            "identification confidence and environmental conditions. "
            "Use ethical, non-destructive methods where feasible and obtain "
            "the required permissions before capture, handling or collection."
        )

        statistics = (
            "Calculate richness, abundance, diversity and evenness using "
            "appropriate estimators. Compare communities using suitable "
            "ordination and dissimilarity measures. Consider rarefaction "
            "or coverage-based methods when sampling completeness differs. "
            "Use GLMs or GLMMs for count or occurrence outcomes where "
            "appropriate. Consider occupancy or detection models when "
            "repeated surveys allow detection probability to be estimated. "
            "Use multivariate community tests only when their assumptions "
            "and sampling structure are appropriate."
        )

        questions = [
            "Which animal groups are included: mammals, reptiles, amphibians, invertebrates or all animals?",
            "Which habitats or locations will you compare?",
            "Is this a field survey, habitat comparison or long-term monitoring study?",
            "Which survey methods are available or planned?",
            "Is your main outcome species richness, abundance, diversity or community composition?"
        ]

    plan["domain"] = target
    plan["domain_title"] = title
    plan["domain_detection"] = "scenario_supported_diversity_classification"
    plan["research_focus"] = title
    plan["proposed_design"] = design
    plan["primary_and_secondary_endpoints"] = endpoints
    plan["sampling_and_data_collection"] = sampling
    plan["statistical_analysis"] = statistics
    plan["clarifying_questions"] = questions

    plan["diversity_study_guidance"] = {
        "study_area": "Define geographic boundaries, habitat types and sampling locations.",
        "sampling_unit": "Specify the point, transect, quadrat, camera station or other taxon-appropriate sampling unit.",
        "sampling_effort": "Standardise survey duration, distance, area, trap effort and timing as appropriate.",
        "identification_quality": "Document identification methods, uncertainty and taxonomic verification.",
        "detection_bias": "Consider imperfect detection, observer effects, weather and seasonal activity.",
        "ethics_and_permissions": "Check local permits, protected-species rules, animal-welfare requirements and institutional approvals before handling or collecting animals.",
        "data_outputs": [
            "Species-by-site observation table",
            "Sampling-site and habitat metadata",
            "Species richness and abundance summary",
            "Diversity-index summary",
            "Community-composition analysis"
        ]
    }

    existing = plan.get("additional_experiments", [])
    if not isinstance(existing, list):
        existing = []

    for priority, name, reason in experiments:
        if not any(
            isinstance(item, dict) and item.get("name") == name
            for item in existing
        ):
            existing.append({
                "priority": priority,
                "name": name,
                "reason": reason
            })

    plan["additional_experiments"] = existing

    warnings = plan.get("important_warnings", [])
    if not isinstance(warnings, list):
        warnings = [str(warnings)] if warnings else []

    warnings.append(
        "Diversity indices and statistical methods must match the sampling "
        "design, taxonomic coverage and sampling completeness. Do not compare "
        "raw species counts without considering differences in survey effort "
        "and detectability."
    )
    plan["important_warnings"] = list(dict.fromkeys(warnings))

    return plan



# GMS_BUDDY_FOUR_RESEARCH_AREAS_V1
# Dedicated scenario-driven designs for enzyme kinetics, metabolomics,
# infectious disease research and diagnostic accuracy studies.

_gms_build_design_before_four_areas_v1 = build_design

def build_design(payload):
    if not isinstance(payload, dict):
        return _gms_build_design_before_four_areas_v1(payload)

    updated = dict(payload)

    text_fields = (
        "scenario", "research_question", "research_focus",
        "context", "setting", "intervention", "outcome"
    )
    scenario = " ".join(
        str(updated.get(key, "") or "") for key in text_fields
    ).lower()

    requested = str(updated.get("domain", "auto") or "auto").lower()

    diagnostic_terms = (
        "diagnostic accuracy", "diagnostic test",
        "diagnostic assay", "diagnostic performance",
        "rapid diagnostic", "rapid test",
        "point-of-care test", "screening test",
        "reference standard", "gold standard",
        "index test", "lateral flow",
        "sensitivity and specificity",
        "specificity and sensitivity",
        "test validation", "clinical validation",
        "diagnostic validation", "test performance",
        "roc curve", "diagnostic biomarker"
    )

    enzyme_terms = (
        "enzyme kinetics", "kinetic parameters",
        "michaelis-menten", "michaelis menten",
        "km and vmax", "km, vmax", "vmax and km",
        "enzyme inhibition", "enzyme inhibitor",
        "substrate concentration", "initial reaction rate",
        "initial velocity", "enzyme activity kinetics",
        "enzyme catalytic activity", "lineweaver-burk"
    )

    metabolomics_terms = (
        "metabolomics", "metabolomic",
        "metabolome", "metabolite profiling",
        "metabolic profiling", "targeted metabolites",
        "untargeted metabolites", "lc-ms metabol",
        "gc-ms metabol", "nmr metabol",
        "metabolic pathway analysis"
    )

    infectious_terms = (
        "infectious disease", "infection model",
        "pathogen-host", "host-pathogen",
        "pathogen infection", "bacterial infection",
        "viral infection", "fungal infection",
        "parasitic infection", "disease transmission",
        "infection surveillance", "infectious agent",
        "infectious pathogen", "infection epidemiology",
        "antimicrobial resistance surveillance",
        "outbreak investigation"
    )

    aliases = {
        "diagnostic": "diagnostic_accuracy",
        "diagnostics": "diagnostic_accuracy",
        "diagnostic_study": "diagnostic_accuracy",
        "enzyme": "enzyme_kinetics",
        "kinetics": "enzyme_kinetics",
        "metabolomic": "metabolomics",
        "infection": "infectious_disease",
        "infectious": "infectious_disease",
    }

    requested = aliases.get(requested, requested)

    explicit_domains = {
        "diagnostic_accuracy",
        "enzyme_kinetics",
        "metabolomics",
        "infectious_disease",
    }

    target = requested if requested in explicit_domains else None

    if target is None and requested in ("", "auto"):
        # Diagnostic study design takes priority when the main question
        # is evaluation or validation of a test.
        if any(term in scenario for term in diagnostic_terms):
            target = "diagnostic_accuracy"
        elif any(term in scenario for term in enzyme_terms):
            target = "enzyme_kinetics"
        elif any(term in scenario for term in metabolomics_terms):
            target = "metabolomics"
        elif any(term in scenario for term in infectious_terms):
            target = "infectious_disease"

    if target is None:
        return _gms_build_design_before_four_areas_v1(payload)

    # Use an existing supported domain as the foundation, then replace
    # the relevant design fields with the dedicated scenario-specific plan.
    base_domains = {
        "enzyme_kinetics": "microbiology",
        "metabolomics": "genetics",
        "infectious_disease": "microbiology",
        "diagnostic_accuracy": "clinical_trial",
    }

    engine_payload = dict(updated)
    engine_payload["domain"] = base_domains[target]

    plan = _gms_build_design_before_four_areas_v1(engine_payload)

    if not isinstance(plan, dict):
        raise ValueError("The research-design engine returned an unexpected result.")

    if target == "enzyme_kinetics":
        title = "Enzyme Kinetics Experimental Design"

        design = (
            "Use a controlled biochemical enzyme-activity study. Define "
            "the enzyme source, substrate, reaction system and primary "
            "kinetic question. Measure initial reaction rates across an "
            "appropriate range of substrate concentrations while keeping "
            "the assay conditions controlled. Establish the linear "
            "measurement interval and confirm that the selected enzyme "
            "concentration gives interpretable initial-rate measurements. "
            "Fit an appropriate kinetic model to estimate Km and Vmax. "
            "If inhibition is being investigated, compare the relevant "
            "inhibitor conditions and select an appropriate inhibition model."
        )

        groups = [
            "Reaction mixture without substrate or enzyme as appropriate for background correction",
            "Complete enzyme-substrate reaction without inhibitor",
            "Substrate concentration series",
            "Inhibitor concentration conditions when inhibition is the research question",
            "Reference or positive-control condition when a validated reference is available"
        ]

        endpoints = [
            "Initial reaction velocity",
            "Michaelis constant (Km)",
            "Maximum reaction velocity (Vmax)",
            "Catalytic efficiency (kcat/Km) when enzyme concentration and active enzyme assumptions permit",
            "Inhibition type and inhibition constant (Ki) when justified",
            "Effects of pH and temperature when they are study variables"
        ]

        experiments = [
            ("Essential", "Substrate concentration-response kinetics",
             "Estimates the relationship between substrate concentration and initial reaction rate."),
            ("Essential", "Enzyme activity and background controls",
             "Distinguishes enzyme-dependent activity from background or non-enzymatic signal."),
            ("Essential", "Initial-rate and assay-linearity assessment",
             "Checks that measured rates are suitable for kinetic modelling."),
            ("Recommended", "Michaelis-Menten nonlinear curve fitting",
             "Estimates Km and Vmax directly from the kinetic data."),
            ("Recommended", "Enzyme concentration optimisation",
             "Checks that the selected enzyme amount produces a measurable and interpretable rate."),
            ("Optional", "Inhibitor concentration-response study",
             "Useful when the research question concerns enzyme inhibition."),
            ("Optional", "pH and temperature dependence",
             "Characterises environmental effects on enzyme activity when scientifically relevant."),
            ("Optional", "Orthogonal product measurement",
             "Can verify assay readout using an independent analytical method.")
        ]

        sampling = (
            "Define the enzyme source, substrate preparation, reaction "
            "conditions, buffer composition, pH, temperature and measurement "
            "method. Record reaction time and instrument settings. Establish "
            "the linear initial-rate interval before fitting kinetic models. "
            "Use suitable blanks and reference controls. Document substrate "
            "purity, enzyme activity units and concentration calculations."
        )

        statistics = (
            "Fit initial-rate data using nonlinear regression to the "
            "Michaelis-Menten model when its assumptions are appropriate. "
            "Inspect residuals, parameter uncertainty and goodness of fit. "
            "Compare alternative models only when justified by the data and "
            "mechanism. For inhibition, fit appropriate competitive, "
            "noncompetitive, uncompetitive or mixed-inhibition models. "
            "Avoid relying on Lineweaver-Burk plots as the primary parameter "
            "estimation method because reciprocal transformation can distort "
            "measurement error."
        )

        questions = [
            "Which enzyme and substrate are you investigating?",
            "What is the enzyme source and activity measurement method?",
            "Are you studying basic kinetics, enzyme inhibition or environmental effects such as pH and temperature?",
            "Which product or signal will be measured?",
            "Do you already know the approximate substrate concentration range?"
        ]

        sample_guidance = (
            "For parameter estimation, plan around the precision required "
            "for Km and Vmax, the expected kinetic range, measurement "
            "variability and the number and distribution of substrate "
            "concentrations. Use pilot data or published assay variability "
            "to justify the design. Do not calculate a sample number without "
            "these inputs."
        )

    elif target == "metabolomics":
        title = "Metabolomics Experimental Design"

        design = (
            "Choose targeted metabolomics when measuring a predefined set "
            "of metabolites, or untargeted metabolomics when exploring "
            "broad metabolic differences. Define biological groups, "
            "specimen type, collection time, storage conditions and "
            "analytical platform. Standardise collection and extraction. "
            "Plan appropriate internal standards, pooled quality-control "
            "material, extraction blanks and analytical blanks. Document "
            "instrument batch, run order, sample preparation and data "
            "processing. Validate important candidate metabolites using "
            "appropriate identification criteria and an independent "
            "targeted method where possible."
        )

        groups = [
            "Biological study groups defined by the research question",
            "Appropriate untreated, vehicle or reference group where relevant",
            "Pooled quality-control samples",
            "Extraction blanks",
            "Instrument or solvent blanks",
            "Internal-standard controls"
        ]

        endpoints = [
            "Absolute or relative metabolite abundance",
            "Differentially abundant metabolites",
            "Metabolic pathway enrichment",
            "Metabolic signatures associated with groups or outcomes",
            "Candidate biomarker performance when clinically justified",
            "Analytical precision and metabolite identification confidence"
        ]

        experiments = [
            ("Essential", "Targeted or untargeted platform selection",
             "Matches the analytical strategy to whether the metabolites are predefined or exploratory."),
            ("Essential", "Standardised specimen collection and extraction",
             "Reduces pre-analytical variation and sample degradation."),
            ("Essential", "Pooled quality-control and blank assessment",
             "Monitors analytical stability, contamination and background signals."),
            ("Essential", "Internal-standard strategy",
             "Supports assessment of extraction and analytical performance."),
            ("Recommended", "LC-MS or GC-MS profiling",
             "Provides broad or targeted metabolite measurement depending on platform and analyte chemistry."),
            ("Recommended", "NMR metabolomics",
             "Can provide complementary metabolite information with different analytical strengths."),
            ("Recommended", "Metabolite identification and pathway analysis",
             "Connects measured features to interpretable biochemical pathways."),
            ("Recommended", "Targeted confirmation of candidate metabolites",
             "Strengthens confidence in important discoveries from exploratory profiling."),
            ("Optional", "Integration with transcriptomics or proteomics",
             "Can provide broader mechanistic interpretation when supported by the study question.")
        ]

        sampling = (
            "Specify specimen type, collection time, fasting or feeding "
            "status where relevant, collection tubes, processing delay, "
            "storage temperature and freeze-thaw handling. Standardise "
            "extraction and record sample preparation batches. Randomise "
            "analytical run order where feasible. Include pooled quality "
            "controls, blanks and suitable internal standards. Record "
            "instrument platform, chromatography, mass-spectrometry or "
            "NMR settings and metabolite identification evidence."
        )

        statistics = (
            "Perform feature filtering and quality assessment before "
            "biological interpretation. Evaluate missingness, signal drift, "
            "batch effects and normalisation choices. Use appropriate "
            "univariate models with multiple-testing correction. Use PCA "
            "for exploratory structure and supervised methods only with "
            "careful cross-validation and protection against overfitting. "
            "Use pathway enrichment with documented metabolite mapping "
            "and identification confidence. Validate candidate biomarkers "
            "independently where possible."
        )

        questions = [
            "Which specimen are you analysing: blood, plasma, serum, urine, tissue, cells or another material?",
            "Is your study targeted or untargeted metabolomics?",
            "Which platform is available: LC-MS, GC-MS or NMR?",
            "What groups, disease states or experimental conditions are being compared?",
            "Is the main goal biomarker discovery, pathway analysis or metabolic mechanism?"
        ]

        sample_guidance = (
            "Determine the study size from the primary metabolite or "
            "multivariate outcome, expected biological variation, desired "
            "power, analytical variability and anticipated missingness. "
            "Use pilot or comparable published metabolomics data. Separate "
            "analytical quality-control planning from the biological "
            "study-size justification. Apply multiple-testing considerations "
            "to exploratory feature discovery."
        )

    elif target == "infectious_disease":
        title = "Infectious Disease Research Design"

        design = (
            "First define whether the study is clinical, epidemiological, "
            "diagnostic, environmental or a laboratory-based host-pathogen "
            "investigation. Specify the infectious agent or disease, host "
            "population, setting, primary research question and outcome. "
            "For observational studies, define case and comparison "
            "populations, exposure variables and disease ascertainment. "
            "For intervention or model studies, specify the approved model, "
            "comparison groups, intervention, observation period and "
            "clinically or biologically meaningful outcomes. Complete "
            "institutional biosafety, ethics and risk assessment before "
            "work involving infectious material."
        )

        groups = [
            "Disease-positive or infected study group as appropriate",
            "Disease-negative or uninfected comparison group",
            "Relevant standard-care or reference group for intervention studies",
            "Exposure or risk-factor categories for epidemiological studies",
            "Appropriate assay or procedural controls"
        ]

        endpoints = [
            "Disease incidence or prevalence",
            "Infection or pathogen detection status",
            "Clinical severity and disease progression",
            "Time to recovery or other time-to-event outcome where relevant",
            "Pathogen or host-response measurements",
            "Antimicrobial susceptibility or resistance profile when relevant",
            "Transmission and exposure indicators",
            "Adverse events and safety outcomes for intervention studies"
        ]

        experiments = [
            ("Essential", "Disease and host definition",
             "Clarifies the infectious agent, host population, case definition and study setting."),
            ("Essential", "Appropriate comparison-group design",
             "Provides a meaningful basis for evaluating disease or exposure associations."),
            ("Essential", "Validated disease or pathogen ascertainment",
             "Reduces outcome misclassification."),
            ("Essential", "Biosafety and ethics assessment",
             "Ensures the proposed work is reviewed for institutional and public-health requirements."),
            ("Recommended", "Molecular or antigen-based pathogen detection",
             "Can support confirmation of infection using an appropriately validated assay."),
            ("Recommended", "Antimicrobial susceptibility assessment",
             "Relevant when treatment response or antimicrobial resistance is part of the research question."),
            ("Recommended", "Host immune-response measurements",
             "Can help investigate host response and disease mechanisms."),
            ("Optional", "Genomic characterisation or sequencing",
             "Useful for strain characterisation, outbreak investigation or resistance surveillance when justified."),
            ("Optional", "Transmission or contact-network analysis",
             "Useful for epidemiological questions about spread and risk factors.")
        ]

        sampling = (
            "Define the target population, setting, case definition, "
            "specimen type and collection time. Use validated collection "
            "and diagnostic procedures appropriate to the agent and "
            "institutional biosafety requirements. Document disease "
            "severity, relevant exposures, treatment history and outcome "
            "definitions. For surveillance, define the sampling frame, "
            "geographic coverage and observation period. Obtain required "
            "ethics, biosafety and public-health approvals."
        )

        statistics = (
            "Use prevalence or incidence estimates for surveillance "
            "questions. Use logistic or other appropriate regression "
            "models for disease status and risk-factor analyses. Use "
            "survival analysis for time-to-event outcomes. Use suitable "
            "count models for incidence or event counts. For intervention "
            "studies, select analysis according to allocation, outcome "
            "type and follow-up structure. Account for confounding, "
            "missing data, clustering and multiple comparisons where relevant."
        )

        questions = [
            "Is this a clinical, epidemiological, animal, environmental or laboratory-based infectious-disease study?",
            "Which infectious agent or disease is being investigated?",
            "What host population or organism is involved?",
            "Is the main aim disease surveillance, risk-factor analysis, treatment evaluation or pathogen characterisation?",
            "Which primary outcome or specimen will be measured?"
        ]

        sample_guidance = (
            "Base the study size on the primary endpoint: prevalence "
            "precision for surveillance, expected effect for comparisons, "
            "or event rates and follow-up for time-to-event studies. "
            "For clustered or outbreak data, account for clustering and "
            "sampling structure. State assumptions and use pilot or "
            "published estimates rather than inventing effect sizes."
        )

    else:
        title = "Diagnostic Accuracy Study Design"

        design = (
            "Design a diagnostic accuracy or assay-validation study. "
            "Define the index test, intended-use population, clinical "
            "setting and an appropriate reference standard. Specify "
            "whether recruitment is prospective or retrospective and "
            "ensure the included participants represent the population "
            "in which the test will be used. Apply the index test and "
            "reference standard using predefined procedures, with "
            "interpretation blinded where feasible. Define thresholds "
            "before analysis when possible and document indeterminate "
            "results, missing results and test failures."
        )

        groups = [
            "Participants or specimens with the target condition according to the reference standard",
            "Participants or specimens without the target condition according to the reference standard",
            "Relevant clinical or disease-spectrum subgroups",
            "Appropriate positive and negative analytical controls for laboratory assays"
        ]

        endpoints = [
            "Sensitivity",
            "Specificity",
            "Positive predictive value",
            "Negative predictive value",
            "Positive and negative likelihood ratios",
            "ROC curve and area under the curve when threshold-based performance is evaluated",
            "Diagnostic accuracy and confidence intervals",
            "Invalid, indeterminate or failed-test rate",
            "Agreement between test methods where appropriate"
        ]

        experiments = [
            ("Essential", "Define index test and reference standard",
             "Establishes exactly what is being evaluated and what determines disease status."),
            ("Essential", "Define intended-use population",
             "Ensures the study population matches the clinical or field context where the test will be used."),
            ("Essential", "Sensitivity and specificity evaluation",
             "Quantifies the ability to identify condition-positive and condition-negative cases."),
            ("Essential", "Blinded test interpretation where feasible",
             "Reduces interpretation bias between the index test and reference standard."),
            ("Recommended", "ROC analysis and threshold assessment",
             "Evaluates performance across possible cut-offs when the test produces a continuous score."),
            ("Recommended", "Predictive values and likelihood ratios",
             "Supports interpretation of test results in the intended-use setting."),
            ("Recommended", "Subgroup and disease-spectrum assessment",
             "Checks whether performance differs across relevant participant or specimen groups."),
            ("Optional", "Inter-method agreement analysis",
             "Useful when comparing two diagnostic methods or readers."),
            ("Optional", "External validation",
             "Evaluates whether test performance generalises to a separate population or setting.")
        ]

        sampling = (
            "Define eligibility criteria and recruit from the intended-use "
            "population. Avoid selecting only obvious cases and healthy "
            "controls when this would create spectrum bias. Document "
            "specimen handling, index-test procedure, reference-standard "
            "procedure, thresholds, readers, blinding and timing between "
            "tests. Record indeterminate results and missing observations. "
            "Follow appropriate diagnostic reporting guidance such as STARD."
        )

        statistics = (
            "Construct a two-by-two diagnostic table and estimate "
            "sensitivity, specificity and confidence intervals. Calculate "
            "predictive values with attention to prevalence and intended "
            "setting. Calculate likelihood ratios. Use ROC analysis for "
            "continuous or ordinal test scores when appropriate. Assess "
            "agreement using suitable methods rather than treating "
            "correlation as agreement. Report indeterminate results and "
            "consider subgroup performance and external validation."
        )

        questions = [
            "What diagnostic test or assay are you evaluating?",
            "What condition or disease should the test detect?",
            "What reference standard will determine the true disease status?",
            "Which population or specimen type will be included?",
            "Is the test qualitative, quantitative or based on a cut-off?"
        ]

        sample_guidance = (
            "Calculate the required number of condition-positive and "
            "condition-negative participants or specimens separately "
            "when needed. Base the calculation on expected sensitivity "
            "and specificity, desired confidence-interval precision, "
            "condition prevalence, indeterminate results and anticipated "
            "missing data. Do not invent a sample size without these inputs."
        )

    plan["domain"] = target
    plan["domain_title"] = title
    plan["domain_detection"] = "scenario_supported_specialist_design"
    plan["research_focus"] = title
    plan["proposed_design"] = design
    plan["suggested_groups"] = groups
    plan["primary_and_secondary_endpoints"] = endpoints
    plan["sampling_and_data_collection"] = sampling
    plan["statistical_analysis"] = statistics
    plan["clarifying_questions"] = questions
    plan["design_specific_sample_size_guidance"] = sample_guidance

    plan["additional_experiments"] = [
        {
            "priority": priority,
            "name": name,
            "reason": reason
        }
        for priority, name, reason in experiments
    ]

    plan["specialist_design_guidance"] = {
        "research_area": target,
        "sample_size": sample_guidance,
        "quality_and_validation": (
            "Predefine the primary outcome, document controls and "
            "measurement procedures, assess data quality and report "
            "uncertainty and limitations."
        ),
        "review_required": True
    }

    warnings = plan.get("important_warnings", [])
    if not isinstance(warnings, list):
        warnings = [str(warnings)] if warnings else []

    if target == "enzyme_kinetics":
        warnings.append(
            "Kinetic parameters are only interpretable when initial-rate "
            "conditions, assay linearity and the selected kinetic model "
            "are appropriate."
        )
    elif target == "metabolomics":
        warnings.append(
            "Metabolomics findings can be affected by pre-analytical "
            "variation, batch effects, missing data and multiple testing. "
            "Candidate metabolites need appropriate identification and validation."
        )
    elif target == "infectious_disease":
        warnings.append(
            "Work involving infectious agents requires institutional "
            "biosafety review, risk assessment, suitable approvals and "
            "validated procedures."
        )
    else:
        warnings.append(
            "Diagnostic accuracy depends on the reference standard, "
            "participant spectrum, prevalence and study setting. "
            "Report confidence intervals and indeterminate results."
        )

    plan["important_warnings"] = list(dict.fromkeys(warnings))

    return plan



# GMS_BUDDY_MOUSE_ONCOLOGY_WIZARD_V1
# Prioritise clear in-vivo mouse cancer-treatment scenarios over the
# broad animal/zoology domain, while preserving the existing design engine.

_gms_build_design_before_mouse_oncology_v1 = build_design


def build_design(payload):
    if not isinstance(payload, dict):
        return _gms_build_design_before_mouse_oncology_v1(payload)

    updated = dict(payload)

    scenario_parts = [
        updated.get("scenario", ""),
        updated.get("research_question", ""),
        updated.get("research_focus", ""),
        updated.get("intervention", ""),
        updated.get("primary_outcome", ""),
        updated.get("additional_context", ""),
    ]
    scenario = " ".join(str(part or "") for part in scenario_parts).lower()

    requested = str(updated.get("domain", "auto") or "auto").lower()

    mouse_terms = (
        "mouse", "mice", "murine", "xenograft",
        "mouse model", "mouse models", "in vivo"
    )
    cancer_terms = (
        "cancer", "anticancer", "anti-cancer", "tumour", "tumor",
        "oncology", "oncological", "neoplasm", "carcinoma",
        "drug efficacy", "antitumour", "antitumor"
    )
    cell_culture_terms = (
        "cell culture", "cancer cell line", "cultured cancer cells",
        "in vitro", "cell line", "cellular cytotoxicity"
    )

    has_mouse = any(term in scenario for term in mouse_terms)
    has_cancer = any(term in scenario for term in cancer_terms)
    is_cell_culture = any(term in scenario for term in cell_culture_terms)

    # Only override a broad or automatic selection. An explicitly selected
    # cell-culture or human clinical design is not silently changed.
    mouse_oncology = (
        has_mouse
        and has_cancer
        and not is_cell_culture
        and requested in ("", "auto", "animal", "mouse")
    )

    if not mouse_oncology:
        return _gms_build_design_before_mouse_oncology_v1(payload)

    updated["domain"] = "mouse"
    plan = _gms_build_design_before_mouse_oncology_v1(updated)

    if not isinstance(plan, dict):
        raise ValueError("The research-design engine returned an unexpected result.")

    # Detect whether the description explicitly says the same mouse is
    # measured repeatedly over time. Do not assume this from "tumour growth".
    repeated_terms = (
        "repeated measurement", "repeated measurements",
        "measured repeatedly", "measure repeatedly",
        "weekly measurement", "weekly measurements", "measured weekly",
        "daily measurement", "daily measurements", "measured daily",
        "measured every week", "measured at weekly intervals",
        "over time", "longitudinal", "serial measurement",
        "serial measurements", "time course", "multiple time points",
        "repeatedly measure", "measurements at different time points"
    )
    repeated_outcome = any(term in scenario for term in repeated_terms)

    # Keep the design guidance focused on the actual mouse oncology question.
    plan["domain"] = "mouse"
    plan["domain_title"] = "Mouse cancer-treatment experiment"
    plan["domain_detection"] = "scenario_supported_mouse_oncology"

    # Identify obvious details from the research description without
    # pretending that unspecified experimental details are known.
    details = plan.get("provided_details", {})
    if not isinstance(details, dict):
        details = {}

    if not str(details.get("model", "")).strip():
        details["model"] = (
            "Inferred from description: mouse. "
            "Mouse strain and specific cancer model are not provided."
        )

    if not str(details.get("intervention", "")).strip():
        if "nanoparticle" in scenario or "nano particle" in scenario:
            details["intervention"] = (
                "Inferred from description: nanoparticle treatment. "
                "Composition, coating, formulation and dose are not provided."
            )
        else:
            details["intervention"] = (
                "Not provided — confirm the treatment or exposure."
            )

    if not str(details.get("primary_outcome", "")).strip():
        details["primary_outcome"] = (
            "Not specified — choose one primary outcome, such as "
            "tumour volume over time, final tumour weight or survival."
        )

    if not str(details.get("study_setting", "")).strip():
        details["study_setting"] = (
            "Not provided — confirm the study facility and experimental setting."
        )

    if not str(details.get("additional_context", "")).strip():
        details["additional_context"] = "No additional details provided."

    plan["provided_details"] = details

    nanoparticle_text = (
        scenario + " " + str(details.get("intervention", ""))
    ).lower()
    nanoparticle_study = any(
        term in nanoparticle_text
        for term in (
            "nanoparticle", "nano particle", "nanomaterial",
            "nanocomposite"
        )
    )

    if nanoparticle_study:
        extra_experiments = plan.setdefault("additional_experiments", [])
        extra_experiments.extend([
            _experiment(
                "recommended",
                "Nanoparticle formulation and characterisation",
                "Confirm and report the nanoparticle composition, coating, "
                "formulation, particle size and distribution, and relevant "
                "stability or characterisation data. The actual formulation "
                "and measured values must come from the study."
            ),
            _experiment(
                "recommended",
                "Treatment and vehicle documentation",
                "Specify the administered dose, dose units, route, frequency, "
                "treatment duration and vehicle. Include a vehicle control "
                "when the formulation or administration procedure requires it. "
                "Buddy does not infer a dose or schedule."
            ),
            _experiment(
                "consider",
                "Biocompatibility and toxicity assessment",
                "Consider suitable animal-welfare observations, body-weight "
                "monitoring, clinical signs and relevant organ or laboratory "
                "assessments according to the nanoparticle, route and approved "
                "study protocol."
            )
        ])

    plan["research_focus"] = (
        "Evaluate the effect of a cancer treatment in an in-vivo mouse model."
    )

    plan["proposed_design"] = (
        "Use a controlled in-vivo mouse experiment. Define the cancer model, "
        "treatment, comparator and one primary outcome before starting. "
        "Allocate eligible mice to the planned groups using an appropriate "
        "randomisation method, and blind outcome assessment where feasible. "
        "If the study has three groups, define what each group represents; "
        "for example, a disease-model control and two treatment conditions "
        "may be appropriate, but the final groups depend on the model, "
        "vehicle and research question."
    )

    plan["suggested_groups"] = [
        "Disease-model control group.",
        "Vehicle control if the treatment formulation requires one.",
        "Treatment group or groups at scientifically justified doses.",
        "Healthy reference group or reference-treatment group only when relevant."
    ]

    plan["primary_and_secondary_endpoints"] = [
        "Choose and confirm one primary cancer-treatment outcome.",
        "Tumour volume or tumour growth may be suitable when this is the intended model and endpoint.",
        "Tumour weight at the planned terminal assessment, if relevant.",
        "Survival or time to a predefined humane endpoint, if this is a study objective.",
        "Histopathology or molecular markers as secondary outcomes when they address the mechanism."
    ]

    survival_text = (
        scenario + " " +
        str(details.get("primary_outcome", ""))
    ).lower()

    survival_outcome = any(
        term in survival_text
        for term in (
            "survival", "time to event", "time-to-event",
            "time to humane endpoint", "time-to-humane-endpoint",
            "overall survival", "progression-free survival"
        )
    )

    if survival_outcome:
        statistical = (
            "For a survival or time-to-event primary outcome, define the "
            "event clearly, the time origin, follow-up period and censoring "
            "rules. Kaplan–Meier curves and a log-rank test may be suitable "
            "for an appropriate unadjusted group comparison. Cox regression "
            "may be considered when its assumptions and event numbers support "
            "it. Ordinary one-way ANOVA is not appropriate for survival time "
            "with censoring. A validated survival sample-size method is "
            "required; the current Sample Size calculator does not provide it."
        )
    elif repeated_outcome:
        statistical = (
            "If tumour volume or another continuous outcome is measured "
            "repeatedly in the same mice, consider a longitudinal mixed-effects "
            "model with treatment, time and their interaction, accounting for "
            "measurements from the same mouse. Do not count each time point "
            "as another independent animal. If the outcome is survival or "
            "time to a humane endpoint, use an appropriate time-to-event "
            "analysis instead."
        )
    else:
        statistical = (
            "If there is one final continuous outcome per mouse, compare "
            "the planned groups using one-way ANOVA when its assumptions are "
            "reasonable. Consider Welch ANOVA for unequal variances or a "
            "suitable alternative when assumptions are not met. If the same "
            "mice will be measured over time, use a longitudinal mixed-effects "
            "approach instead. The final test depends on the confirmed primary "
            "outcome and measurement schedule."
        )

    plan["statistical_analysis"] = statistical

    plan["sampling_and_data_collection"] = (
        "Record each mouse as an individual experimental unit only when "
        "treatment is independently assigned to individual mice. Record "
        "mouse identifier, group, treatment, measurement date and outcome. "
        "If treatment is assigned to whole cages, the cage may be the "
        "experimental unit and the analysis must account for clustering. "
        "Repeated measurements, multiple tissues and technical assay "
        "replicates from one mouse do not create additional independent mice."
    )

    plan["sample_size_planning"] = {
        "status": "inputs_required",
        "message": (
            "A defensible mouse sample size cannot be calculated from the "
            "description alone. Confirm the primary outcome, the smallest "
            "important treatment difference and expected variability. "
            "Then use the Sample Size module. Do not treat repeated "
            "measurements or technical replicates as extra animals."
        ),
        "required_inputs": [
            "Confirmed primary outcome and measurement schedule",
            "Experimental unit: individual mouse, cage or another assigned unit",
            "Number of groups, treatment conditions and allocation",
            "Expected treatment difference from relevant evidence or a justified target",
            "Expected variability from relevant evidence or pilot data",
            "Power and significance level",
            "Justified allowance for exclusions or unusable observations",
            "Whether measurements are repeated, clustered or time-to-event"
        ]
    }

    plan["clarifying_questions"] = [
        "Which mouse cancer model or tumour type will you use? Please provide the mouse strain and model if known.",
        "What is the primary outcome: tumour volume over time, final tumour weight, survival or another measurement?",
        "How many treatment groups or dose conditions are planned, and what does each group receive?",
        "Will the same mice be measured repeatedly, or will each mouse have one final measurement?"
    ]

    if nanoparticle_study:
        plan["clarifying_questions"].append(
            "What is the nanoparticle composition or formulation, dose, "
            "administration route and treatment schedule? If these are not "
            "decided yet, leave them unconfirmed."
        )

    # Retain only the cautions that are directly relevant to this design.
    plan["important_warnings"] = [
        "Confirm the cancer model, primary outcome and treatment allocation before finalising the design.",
        "If treatment is assigned by cage, account for cage-level clustering rather than assuming every mouse is independent.",
        "Obtain institutional animal ethics approval, apply humane endpoints and follow appropriate animal-welfare and reporting guidance.",
        "A numerical sample size is not available until the primary outcome, expected difference and variability are justified."
    ]

    plan["scenario_specific_recommendations"] = {
        "design_details": [
            plan["proposed_design"]
        ],
        "group_details": plan["suggested_groups"],
        "endpoints": plan["primary_and_secondary_endpoints"],
        "sampling_details": [
            plan["sampling_and_data_collection"]
        ],
        "analysis_details": [
            plan["statistical_analysis"]
        ],
        "cautions": plan["important_warnings"]
    }

    plan["review_required"] = True
    return plan
