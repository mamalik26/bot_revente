#!/usr/bin/env python3
"""
Système de notification pour le bot de revente
"""

import json
import logging
from datetime import datetime
from typing import List, Dict
import glob

class NotificationSystem:
    def __init__(self, config_path: str = '/home/ubuntu/resale_bot_config.json'):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
    
    def generate_opportunities_report(self, opportunities_file: str) -> str:
        """Génère un rapport des opportunités trouvées"""
        try:
            with open(opportunities_file, 'r', encoding='utf-8') as f:
                opportunities = json.load(f)
            
            if not opportunities:
                return "Aucune opportunité trouvée lors de cette analyse."
            
            # Tri par marge décroissante
            opportunities.sort(key=lambda x: x['potential_margin'], reverse=True)
            
            report = f"""
# 🎯 RAPPORT D'OPPORTUNITÉS DE REVENTE
**Date d'analyse:** {datetime.now().strftime('%d/%m/%Y à %H:%M')}
**Nombre d'opportunités:** {len(opportunities)}

## 📊 RÉSUMÉ EXÉCUTIF
- **Marge totale potentielle:** {sum(opp['potential_margin'] for opp in opportunities):.2f} CHF
- **Marge moyenne:** {sum(opp['potential_margin'] for opp in opportunities) / len(opportunities):.2f} CHF
- **Meilleure opportunité:** {opportunities[0]['potential_margin']:.2f} CHF

## 🏆 TOP 10 OPPORTUNITÉS

"""
            
            for i, opp in enumerate(opportunities[:10], 1):
                report += f"""
### {i}. {opp['title']}
- **Prix d'achat:** {opp['price']} CHF
- **Prix marché estimé:** {opp['estimated_market_price']:.2f} CHF
- **🎯 MARGE POTENTIELLE:** {opp['potential_margin']:.2f} CHF
- **Score de rotation:** {opp['turnover_score']:.2f}/1.0
- **Plateforme:** {opp['platform']}
- **Catégorie:** {opp['category']}
- **Lien:** {opp['url']}

---
"""
            
            # Analyse par plateforme
            platforms = {}
            for opp in opportunities:
                platform = opp['platform']
                if platform not in platforms:
                    platforms[platform] = {'count': 0, 'total_margin': 0}
                platforms[platform]['count'] += 1
                platforms[platform]['total_margin'] += opp['potential_margin']
            
            report += "\n## 📈 ANALYSE PAR PLATEFORME\n\n"
            for platform, data in platforms.items():
                avg_margin = data['total_margin'] / data['count']
                report += f"- **{platform}:** {data['count']} opportunités, marge moyenne {avg_margin:.2f} CHF\n"
            
            # Analyse par catégorie
            categories = {}
            for opp in opportunities:
                category = opp['category']
                if category not in categories:
                    categories[category] = {'count': 0, 'total_margin': 0}
                categories[category]['count'] += 1
                categories[category]['total_margin'] += opp['potential_margin']
            
            report += "\n## 🏷️ ANALYSE PAR CATÉGORIE\n\n"
            for category, data in sorted(categories.items(), key=lambda x: x[1]['total_margin'], reverse=True):
                avg_margin = data['total_margin'] / data['count']
                report += f"- **{category}:** {data['count']} opportunités, marge moyenne {avg_margin:.2f} CHF\n"
            
            return report
            
        except Exception as e:
            logging.error(f"Erreur génération rapport: {e}")
            return f"Erreur lors de la génération du rapport: {e}"
    
    def generate_contact_report(self) -> str:
        """Génère un rapport des contacts effectués"""
        try:
            contact_log_file = '/home/ubuntu/contact_log.json'
            manual_contacts_file = '/home/ubuntu/manual_contacts.json'
            
            report = "\n## 📞 RAPPORT DES CONTACTS\n\n"
            
            # Contacts automatiques
            try:
                with open(contact_log_file, 'r', encoding='utf-8') as f:
                    contacts = [json.loads(line) for line in f if line.strip()]
                
                successful_contacts = [c for c in contacts if c['success']]
                report += f"- **Contacts automatiques envoyés:** {len(successful_contacts)}\n"
                report += f"- **Contacts échoués:** {len(contacts) - len(successful_contacts)}\n"
                
                if successful_contacts:
                    total_margin = sum(c['potential_margin'] for c in successful_contacts)
                    report += f"- **Marge totale des produits contactés:** {total_margin:.2f} CHF\n"
                
            except FileNotFoundError:
                report += "- Aucun contact automatique effectué\n"
            
            # Contacts manuels requis
            try:
                with open(manual_contacts_file, 'r', encoding='utf-8') as f:
                    manual_contacts = [json.loads(line) for line in f if line.strip()]
                
                report += f"- **Contacts manuels requis:** {len(manual_contacts)}\n"
                
                if manual_contacts:
                    report += "\n### 📋 CONTACTS MANUELS À EFFECTUER:\n\n"
                    for i, contact in enumerate(manual_contacts[-5:], 1):  # 5 derniers
                        product = contact['product']
                        contact_info = contact['contact_info']
                        report += f"{i}. **{product['title']}** (Marge: {product['potential_margin']:.2f} CHF)\n"
                        report += f"   - Vendeur: {contact_info.get('seller_name', 'N/A')}\n"
                        report += f"   - Contact: {contact_info.get('contact_value', 'Voir URL')}\n"
                        report += f"   - URL: {product['url']}\n\n"
                
            except FileNotFoundError:
                report += "- Aucun contact manuel requis\n"
            
            return report
            
        except Exception as e:
            logging.error(f"Erreur génération rapport contacts: {e}")
            return f"Erreur rapport contacts: {e}"
    
    def send_notification(self, opportunities_file: str):
        """Envoie une notification complète"""
        try:
            # Génération du rapport complet
            opportunities_report = self.generate_opportunities_report(opportunities_file)
            contact_report = self.generate_contact_report()
            
            full_report = opportunities_report + contact_report
            
            # Ajout de recommandations
            full_report += self.generate_recommendations(opportunities_file)
            
            # Sauvegarde du rapport
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_file = f"/home/ubuntu/rapport_opportunites_{timestamp}.md"
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(full_report)
            
            logging.info(f"Rapport sauvegardé: {report_file}")
            
            # Ici, on pourrait envoyer par email via Gmail_Tool
            print(f"📧 Rapport généré: {report_file}")
            print("=" * 60)
            print(full_report[:1000] + "..." if len(full_report) > 1000 else full_report)
            
            return report_file
            
        except Exception as e:
            logging.error(f"Erreur envoi notification: {e}")
            return None
    
    def generate_recommendations(self, opportunities_file: str) -> str:
        """Génère des recommandations basées sur l'analyse"""
        try:
            with open(opportunities_file, 'r', encoding='utf-8') as f:
                opportunities = json.load(f)
            
            if not opportunities:
                return "\n## 💡 RECOMMANDATIONS\n\nAucune recommandation disponible.\n"
            
            recommendations = "\n## 💡 RECOMMANDATIONS\n\n"
            
            # Analyse des tendances
            high_margin_ops = [opp for opp in opportunities if opp['potential_margin'] > 100]
            if high_margin_ops:
                recommendations += f"🎯 **{len(high_margin_ops)} opportunités à très forte marge (>100 CHF)** - Priorité maximale!\n\n"
            
            # Recommandations par catégorie
            categories = {}
            for opp in opportunities:
                category = opp['category']
                if category not in categories:
                    categories[category] = []
                categories[category].append(opp['potential_margin'])
            
            best_category = max(categories.items(), key=lambda x: sum(x[1]))
            recommendations += f"📈 **Catégorie la plus rentable:** {best_category[0]} (marge totale: {sum(best_category[1]):.2f} CHF)\n\n"
            
            # Recommandations par plateforme
            platforms = {}
            for opp in opportunities:
                platform = opp['platform']
                if platform not in platforms:
                    platforms[platform] = []
                platforms[platform].append(opp['potential_margin'])
            
            best_platform = max(platforms.items(), key=lambda x: len(x[1]))
            recommendations += f"🏪 **Plateforme la plus active:** {best_platform[0]} ({len(best_platform[1])} opportunités)\n\n"
            
            # Actions recommandées
            recommendations += "### 🎯 ACTIONS RECOMMANDÉES:\n\n"
            recommendations += "1. **Contacter immédiatement** les vendeurs des 3 meilleures opportunités\n"
            recommendations += "2. **Surveiller** les catégories les plus rentables\n"
            recommendations += "3. **Négocier agressivement** sur les produits à forte marge\n"
            recommendations += "4. **Vérifier l'état** des produits avant achat\n"
            recommendations += "5. **Préparer la revente** sur les plateformes appropriées\n\n"
            
            return recommendations
            
        except Exception as e:
            logging.error(f"Erreur génération recommandations: {e}")
            return "\n## 💡 RECOMMANDATIONS\n\nErreur lors de la génération des recommandations.\n"

def main():
    """Test du système de notification"""
    try:
        notifier = NotificationSystem()
        
        # Recherche du dernier fichier d'opportunités
        opportunity_files = glob.glob('/home/ubuntu/opportunities_*.json')
        
        if opportunity_files:
            latest_file = max(opportunity_files)
            print(f"Génération du rapport pour: {latest_file}")
            report_file = notifier.send_notification(latest_file)
            if report_file:
                print(f"✅ Rapport généré avec succès: {report_file}")
            else:
                print("❌ Erreur lors de la génération du rapport")
        else:
            print("Aucun fichier d'opportunités trouvé")
            
    except Exception as e:
        logging.error(f"Erreur dans main: {e}")
        print(f"Erreur: {e}")

if __name__ == "__main__":
    main()