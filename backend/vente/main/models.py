
from django.db import models, transaction
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Sum
from django.core.exceptions import ValidationError
from decimal import Decimal


# ==========================================================
# 1. PROFIL UTILISATEUR
# ==========================================================

class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="api_profile"
    )
    api_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )
    api_key_expiration_datetime = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.user.username


# ==========================================================
# 2. ROLE
# ==========================================================

class Role(models.Model):
    id_role = models.AutoField(primary_key=True)
    nom_role = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nom_role


# ==========================================================
# 3. PERMISSION
# ==========================================================

class Permission(models.Model):
    id_permission = models.AutoField(primary_key=True)
    nom_permission = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nom_permission


# ==========================================================
# 4. UTILISATEUR
# ==========================================================

class Utilisateur(models.Model):
    matriculeutilisa = models.BigAutoField(primary_key=True)

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil_cnra"
    )

    roles = models.ManyToManyField(
        Role,
        related_name="utilisateurs",
        blank=True
    )

    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


# ==========================================================
# 5. PERSONNEL
# ==========================================================

class Personnel(models.Model):
    matriculeperso = models.BigAutoField(primary_key=True)
    nom_prenom = models.CharField(max_length=150)
    fonction = models.CharField(max_length=100)
    contactperso = models.CharField(max_length=30)

    email = models.EmailField(
        unique=True,
        null=True,
        blank=True
    )

    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom_prenom


# ==========================================================
# 6. CLIENT
# ==========================================================

class Client(models.Model):
    codeclient = models.CharField(
        max_length=30,
        primary_key=True
    )

    nom_prenom = models.CharField(max_length=150)
    contact = models.CharField(max_length=30)

    email = models.EmailField(
        null=True,
        blank=True
    )

    region = models.CharField(max_length=100)
    cni = models.CharField(max_length=50, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)

    date_creation = models.DateTimeField(auto_now_add=True)

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clients"
    )

    def __str__(self):
        return self.nom_prenom


# ==========================================================
# 7. CATEGORIE PRODUIT
# ==========================================================

class CategorieProduit(models.Model):
    id_categorie = models.AutoField(primary_key=True)
    nom_categorie = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom_categorie


# ==========================================================
# 8. PRODUIT
# ==========================================================

class Produit(models.Model):
    codeproduit = models.CharField(
        max_length=30,
        primary_key=True
    )

    designationprod = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)

    categorie = models.ForeignKey(
        CategorieProduit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="produits"
    )

    prix_unitaire_local = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    prix_unitaire_externe = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    stockdisponible = models.PositiveIntegerField(default=0)
    seuil_alerte = models.PositiveIntegerField(default=5)
    actif = models.BooleanField(default=True)

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="produits"
    )

    def __str__(self):
        return self.designationprod

    @property
    def stock_faible(self):
        return self.stockdisponible <= self.seuil_alerte


# ==========================================================
# 9. CONTRAT
# Un contrat concerne un seul produit
# ==========================================================

class Contrat(models.Model):

    TYPE_VENTE = [
        ("LOCAL", "Vente locale"),
        ("EXTERNE", "Vente externe"),
    ]

    MODE_PAIEMENT = [
        ("ESPECES", "Espèces"),
        ("CHEQUE", "Chèque"),
        ("VIREMENT", "Virement bancaire"),
        ("MOBILE_MONEY", "Mobile Money"),
        ("WAVE", "Wave"),
    ]

    STATUT = [
        ("EN_ATTENTE", "En attente"),
        ("EN_COURS", "En cours"),
        ("PAYE", "Payé"),
        ("ANNULE", "Annulé"),
    ]

    # Informations générales
    numcontrat = models.CharField(
        max_length=30,
        primary_key=True
    )

    datecontrat = models.DateTimeField(
        auto_now_add=True
    )

    typevente = models.CharField(
        max_length=20,
        choices=TYPE_VENTE
    )

    modepaiement = models.CharField(
        max_length=30,
        choices=MODE_PAIEMENT,
        null=True,
        blank=True
    )

    # Informations financières
    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    prix_unitaire = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    pourcentage_securite = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        validators=[
            MinValueValidator(Decimal("0")),
            MaxValueValidator(Decimal("5"))
        ]
    )

    volant_securite = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0")
    )

    remise = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0")
    )

    frais_timbre = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )

    montant_total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0")
    )

    # Livraison
    date_rdv_livraison = models.DateField(
        null=True,
        blank=True
    )

    # Responsables du contrat
    cdex = models.ForeignKey(
        "Personnel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contrats_cdex"
    )

    directeur_station = models.ForeignKey(
        "Personnel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contrats_directeur_station"
    )

    # État et observation
    statut = models.CharField(
        max_length=20,
        choices=STATUT,
        default="EN_ATTENTE"
    )

    observation = models.TextField(
        null=True,
        blank=True
    )

    # Relations
    client = models.ForeignKey(
        "Client",
        on_delete=models.PROTECT,
        related_name="contrats"
    )

    produit = models.ForeignKey(
        "Produit",
        on_delete=models.PROTECT,
        related_name="contrats"
    )

    utilisateur = models.ForeignKey(
        "Utilisateur",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contrats"
    )

    def save(self, *args, **kwargs):
        """
        Calcule automatiquement :
        - le volant de sécurité ;
        - la remise ;
        - les frais de timbre applicables ;
        - le montant total.
        """

        quantite = Decimal(str(self.quantite or 0))
        prix = self.prix_unitaire or Decimal("0")
        pourcentage = self.pourcentage_securite or Decimal("0")

        montant_ht = quantite * prix

        # Le volant de sécurité correspond au double du pourcentage.
        self.volant_securite = pourcentage * Decimal("2")

        # Calcul de la remise.
        self.remise = (
            montant_ht * self.volant_securite
        ) / Decimal("100")

        # Les frais de timbre ne s'appliquent qu'aux paiements en espèces.
        if self.modepaiement != "ESPECES":
            self.frais_timbre = Decimal("0")

        # Calcul du montant total.
        self.montant_total = (
            montant_ht
            - self.remise
            + (self.frais_timbre or Decimal("0"))
        )

        super().save(*args, **kwargs)

    @property
    def cumul_versement(self):
        total = self.versements.aggregate(
            total=Sum("montant_verse")
        )["total"]

        return total or Decimal("0")

    @property
    def reste_a_payer(self):
        return self.montant_total - self.cumul_versement

    @property
    def cumul_livraison(self):
        total = self.livraisons.filter(
            statut="LIVREE"
        ).aggregate(
            total=Sum("quantite_livree")
        )["total"]

        return total or 0

    @property
    def reste_a_livrer(self):
        return max(0, self.quantite - self.cumul_livraison)

    @property
    def honore(self):
        return self.cumul_livraison >= self.quantite

    def __str__(self):
        return self.numcontrat


# ==========================================================
# 10. VERSEMENT
# ==========================================================


class Versement(models.Model):

    MODE_PAIEMENT = [
        ("ESPECES", "Espèces"),
        ("CHEQUE", "Chèque"),
        ("VIREMENT", "Virement bancaire"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    LIEUX_VERSEMENT = [
        ("DIVO", "Divo"),
        ("BOUAKE", "Bouaké"),
        ("DABOU", "Dabou"),
        ("LA_ME", "La Mé"),
    ]

    TYPES_PIECE = [
        ("CNI", "Carte nationale d'identité"),
        ("PASSEPORT", "Passeport"),
        ("PERMIS", "Permis de conduire"),
        ("CARTE_PRO", "Carte professionnelle"),
        ("AUTRE", "Autre"),
    ]

    STATUT = [
        ("VALIDE", "Validé"),
        ("ANNULE", "Annulé"),
    ]

    # Identifiant automatique Django
    id = models.AutoField(primary_key=True)

    # Numéro généré automatiquement : VERS-1, VERS-2...
    numversement = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
        blank=True,
        null=True
    )

    # Date et heure automatiques
    dateversement = models.DateField(
        auto_now_add=True
    )

    heureversement = models.TimeField(
        auto_now_add=True
    )

    # Montant du versement
    montant_verse = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))]
    )

    # Mode de paiement
    modepaiement = models.CharField(
        max_length=30,
        choices=MODE_PAIEMENT
    )

    # Informations du chèque
    numero_cheque = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    # Banque
    nom_banque = models.CharField(
        max_length=150,
        null=True,
        blank=True
    )

    # Informations du virement
    numero_ordre_versement = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    date_ordre_versement = models.DateField(
        null=True,
        blank=True
    )

    # Lieu du versement
    lieu = models.CharField(
        max_length=30,
        choices=LIEUX_VERSEMENT
    )

    # Pièce justificative
    piece = models.CharField(
    max_length=30,
    choices=TYPES_PIECE,
    null=True,
    blank=True
    )

    numero_piece = models.CharField(
    max_length=100,
    null=True,
    blank=True
    )
    

    # Observation
    observation = models.TextField(
        null=True,
        blank=True
    )

    # Contrat concerné
    contrat = models.ForeignKey(
        "Contrat",
        on_delete=models.PROTECT,
        related_name="versements"
    )

    # Caissier connecté
    utilisateur = models.ForeignKey(
        "Utilisateur",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versements"
    )

    # CSAF
    personnel = models.ForeignKey(
        "Personnel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versements"
    )

    # Statut du versement
    statut = models.CharField(
        max_length=20,
        choices=STATUT,
        default="VALIDE"
    )

    class Meta:
        db_table = "versement"
        ordering = ["-dateversement", "-heureversement"]
        verbose_name = "Versement"
        verbose_name_plural = "Versements"

    def clean(self):
        super().clean()

        erreurs = {}

        # Vérifier le montant par rapport au reste à payer
        if self.contrat_id and self.montant_verse is not None:

            contrat = self.contrat

            total_autres = Versement.objects.filter(
                contrat_id=self.contrat_id,
                statut="VALIDE"
            ).exclude(
                pk=self.pk
            ).aggregate(
                total=Sum("montant_verse")
            )["total"] or Decimal("0.00")

            if self.statut == "VALIDE":
                reste = contrat.montant_total - total_autres

                if self.montant_verse > reste:
                    erreurs["montant_verse"] = (
                        "Le montant du versement dépasse le reste à payer."
                    )

        # Vérifier les informations du chèque
        if self.modepaiement == "CHEQUE":
            if not self.numero_cheque:
                erreurs["numero_cheque"] = (
                    "Le numéro du chèque est obligatoire."
                )

            if not self.nom_banque:
                erreurs["nom_banque"] = (
                    "Le nom de la banque est obligatoire."
                )

        # Vérifier les informations du virement
        if self.modepaiement == "VIREMENT":
            if not self.numero_ordre_versement:
                erreurs["numero_ordre_versement"] = (
                    "Le numéro d'ordre de versement est obligatoire."
                )

            if not self.nom_banque:
                erreurs["nom_banque"] = (
                    "Le nom de la banque est obligatoire."
                )

            if not self.date_ordre_versement:
                erreurs["date_ordre_versement"] = (
                    "La date d'ordre de versement est obligatoire."
                )

        if erreurs:
            raise ValidationError(erreurs)

    def actualiser_contrat(self):
        """
        Recalculer le cumul des versements valides
        et le reste à payer du contrat.
        """

        contrat = Contrat.objects.select_for_update().get(
            pk=self.contrat_id
        )

        cumul = Versement.objects.filter(
            contrat_id=self.contrat_id,
            statut="VALIDE"
        ).aggregate(
            total=Sum("montant_verse")
        )["total"] or Decimal("0.00")

        contrat.cumul_versement = cumul

        contrat.reste_a_payer = max(
            contrat.montant_total - cumul,
            Decimal("0.00")
        )

        contrat.save(
            update_fields=[
                "cumul_versement",
                "reste_a_payer"
            ]
        )

    @transaction.atomic
    def save(self, *args, **kwargs):

        ancien = None

        if self.pk:
            ancien = Versement.objects.filter(
                pk=self.pk
            ).first()

        # Empêcher de déplacer un versement vers un autre contrat
        if ancien and ancien.contrat_id != self.contrat_id:
            raise ValidationError(
                "Le contrat d'un versement existant ne peut pas être modifié."
            )

        # Verrouiller le contrat pendant l'enregistrement
        contrat = Contrat.objects.select_for_update().get(
            pk=self.contrat_id
        )

        self.contrat = contrat

        # Valider les données avant enregistrement
        self.full_clean()

        super().save(*args, **kwargs)

        # Générer le numéro après obtention de l'identifiant
        if not self.numversement:
            self.numversement = f"VERS-{self.pk}"

            super().save(
                update_fields=["numversement"]
            )

        # Actualiser les montants du contrat
        self.actualiser_contrat()

    @transaction.atomic
    def delete(self, *args, **kwargs):

        if self.statut == "VALIDE":
            raise ValidationError(
                "Un versement validé ne peut pas être supprimé. "
                "Il doit être annulé."
            )

        contrat_id = self.contrat_id

        Contrat.objects.select_for_update().get(
            pk=contrat_id
        )

        resultat = super().delete(*args, **kwargs)

        self.contrat_id = contrat_id
        self.actualiser_contrat()

        return resultat

    def annuler(self):
        """
        Annuler un versement sans le supprimer.
        """

        if self.statut == "ANNULE":
            raise ValidationError(
                "Ce versement est déjà annulé."
            )

        with transaction.atomic():

            Contrat.objects.select_for_update().get(
                pk=self.contrat_id
            )

            self.statut = "ANNULE"

            super().save(
                update_fields=["statut"]
            )

            self.actualiser_contrat()

    def __str__(self):
        return self.numversement or f"Versement {self.pk}"



# ==========================================================
# 11. LIVRAISON
# ==========================================================

class Livraison(models.Model):

    STATUT = [
        ("EN_PREPARATION", "En préparation"),
        ("EN_COURS", "En cours"),
        ("LIVREE", "Livrée"),
        ("ANNULEE", "Annulée"),
    ]

    numlivraison = models.CharField(
        max_length=30,
        primary_key=True
    )

    datelivraison = models.DateField(auto_now_add=True)

    statut = models.CharField(
        max_length=30,
        choices=STATUT,
        default="EN_PREPARATION"
    )

    quantite_livree = models.PositiveIntegerField(default=0)

    adresse = models.TextField(blank=True, null=True)
    observation = models.TextField(blank=True, null=True)

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.PROTECT,
        related_name="livraisons"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livraisons"
    )

    personnel = models.ForeignKey(
        Personnel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="livraisons"
    )

    def clean(self):
        if not self.contrat_id:
            return

        deja_livre = self.contrat.cumul_livraison

        if self.pk:
            ancienne = Livraison.objects.filter(
                pk=self.pk,
                statut="LIVREE"
            ).first()

            if ancienne:
                deja_livre -= ancienne.quantite_livree

        nouvelle_quantite = self.quantite_livree if self.statut == "LIVREE" else 0

        if deja_livre + nouvelle_quantite > self.contrat.quantite:
            raise ValidationError(
                "La quantité livrée dépasse la quantité commandée."
            )

    def __str__(self):
        return self.numlivraison


# ==========================================================
# 12. BON DE LIVRAISON
# ==========================================================

class BonLivraison(models.Model):

    idbonlivre = models.BigAutoField(primary_key=True)

    numero_bon = models.CharField(
        max_length=50,
        unique=True
    )

    date_emission = models.DateTimeField(auto_now_add=True)

    livraison = models.OneToOneField(
        Livraison,
        on_delete=models.PROTECT,
        related_name="bon_livraison"
    )

    observation = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.numero_bon


# ==========================================================
# 13. STOCK
# Remplace complètement Stock
# ==========================================================

class Stock(models.Model):

    TYPE_STOCK = [
        ("ENTREE", "Entrée de stock"),
        ("SORTIE", "Sortie de stock"),
    ]

    numstock = models.CharField(
        max_length=30,
        primary_key=True
    )

    date_stock = models.DateTimeField(auto_now_add=True)

    type_stock = models.CharField(
        max_length=20,
        choices=TYPE_STOCK
    )

    quantite = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    motif = models.CharField(max_length=150)
    observation = models.TextField(blank=True, null=True)

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="stocks"
    )

    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stocks"
    )

    contrat = models.ForeignKey(
        Contrat,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stocks"
    )

    livraison = models.ForeignKey(
        Livraison,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stocks"
    )

    def save(self, *args, **kwargs):
        with transaction.atomic():

            ancien = None

            if self.pk:
                ancien = Stock.objects.select_for_update().filter(
                    pk=self.pk
                ).first()

            # Annuler l'effet de l'ancien enregistrement
            if ancien:
                ancien_produit = Produit.objects.select_for_update().get(
                    pk=ancien.produit_id
                )

                if ancien.type_stock == "ENTREE":
                    ancien_produit.stockdisponible -= ancien.quantite
                else:
                    ancien_produit.stockdisponible += ancien.quantite

                ancien_produit.save(
                    update_fields=["stockdisponible"]
                )

            # Appliquer le nouvel enregistrement
            produit = Produit.objects.select_for_update().get(
                pk=self.produit_id
            )

            if self.type_stock == "ENTREE":
                produit.stockdisponible += self.quantite

            elif self.type_stock == "SORTIE":
                if produit.stockdisponible < self.quantite:
                    raise ValidationError(
                        "Stock insuffisant pour effectuer cette sortie."
                    )

                produit.stockdisponible -= self.quantite

            produit.save(update_fields=["stockdisponible"])

            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        with transaction.atomic():

            produit = Produit.objects.select_for_update().get(
                pk=self.produit_id
            )

            # Annuler l'effet de l'enregistrement supprimé
            if self.type_stock == "ENTREE":
                if produit.stockdisponible < self.quantite:
                    raise ValidationError(
                        "Impossible de supprimer cette entrée : "
                        "le stock actuel est insuffisant."
                    )

                produit.stockdisponible -= self.quantite

            else:
                produit.stockdisponible += self.quantite

            produit.save(update_fields=["stockdisponible"])

            super().delete(*args, **kwargs)

    def __str__(self):
        return self.numstock
