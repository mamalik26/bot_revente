#!/usr/bin/env python3
"""
Bot principal de recherche d'opportunités de revente
Orchestre l'analyse, le contact et les notifications
"""

import sys
import os
import logging
from datetime import datetime

# Ajout du répertoire courant au path
sys.path.append('/home/ubuntu')

from resale_analyzer import ResaleAnalyzer
from contact_manager import ContactManager
from notification_system import NotificationSystem

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/home/ubuntu/resale_bot_main.log'),
        logging.StreamHandler()
    ]
)

class ResaleBot:
    def __init__(self):
        self.analyzer = ResaleAnalyzer()
        self.contact_manager = ContactManager()
        self.notifier = NotificationSystem()
        
    def run_full_cycle(self):
        """Exécute un cycle complet d'analyse et de contact"""
        try:
            logging.info("🚀 Début du cycle d'analyse des opportunités")
            
            # 1. Analyse des opportunités
            logging.info("📊 Phase 1: Analyse des opportunités")
            opportunities = self.analyzer.analyze_opportunities()
            
            if not opportunities:
                logging.info("Aucune opportunité trouvée avec les critères actuels")
                return
            
            # 2. Sauvegarde des opportunités
            opportunities_file = self.analyzer.save_opportunities(opportunities)
            logging.info(f"💾 Opportunités sauvegardées: {opportunities_file}")
            
            # 3. Contact des vendeurs
            logging.info("📞 Phase 2: Contact des vendeurs")
            contacts_sent = self.contact_manager.process_opportunities(opportunities_file)
            logging.info(f"📧 Contacts envoyés: {contacts_sent}")
            
            # 4. Génération et envoi du rapport
            logging.info("📋 Phase 3: Génération du rapport")
            report_file = self.notifier.send_notification(opportunities_file)
            
            if report_file:
                logging.info(f"✅ Rapport généré: {report_file}")
                
                # Affichage du résumé
                self.display_summary(opportunities, contacts_sent, report_file)
            else:
                logging.error("❌ Erreur lors de la génération du rapport")
            
            logging.info("🏁 Cycle terminé avec succès")
            
        except Exception as e:
            logging.error(f"❌ Erreur dans le cycle principal: {e}")
            raise
    
    def display_summary(self, opportunities, contacts_sent, report_file):
        """Affiche un résumé de l'exécution"""
        print("\n" + "="*60)
        print("🎯 RÉSUMÉ DE L'EXÉCUTION")
        print("="*60)
        print(f"📅 Date: {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        print(f"🔍 Opportunités trouvées: {len(opportunities)}")
        
        if opportunities:
            total_margin = sum(opp.potential_margin for opp in opportunities)
            best_margin = max(opp.potential_margin for opp in opportunities)
            print(f"💰 Marge totale potentielle: {total_margin:.2f} CHF")
            print(f"🏆 Meilleure opportunité: {best_margin:.2f} CHF")
        
        print(f"📞 Contacts envoyés: {contacts_sent}")
        print(f"📋 Rapport: {report_file}")
        
        # Top 3 des opportunités
        if len(opportunities) > 0:
            print("\n🏆 TOP 3 OPPORTUNITÉS:")
            for i, opp in enumerate(opportunities[:3], 1):
                print(f"{i}. {opp.title[:50]}...")
                print(f"   💰 Marge: {opp.potential_margin:.2f} CHF")
                print(f"   🏪 {opp.platform} - {opp.price} CHF")
        
        print("="*60)
    
    def run_analysis_only(self):
        """Exécute uniquement l'analyse sans contact"""
        try:
            logging.info("🔍 Analyse uniquement (sans contact)")
            
            opportunities = self.analyzer.analyze_opportunities()
            
            if opportunities:
                opportunities_file = self.analyzer.save_opportunities(opportunities)
                report_file = self.notifier.send_notification(opportunities_file)
                
                self.display_summary(opportunities, 0, report_file)
            else:
                print("Aucune opportunité trouvée")
                
        except Exception as e:
            logging.error(f"Erreur analyse: {e}")
            raise
    
    def run_contact_only(self):
        """Exécute uniquement le contact sur les dernières opportunités"""
        try:
            import glob
            
            # Recherche du dernier fichier d'opportunités
            opportunity_files = glob.glob('/home/ubuntu/opportunities_*.json')
            
            if not opportunity_files:
                print("Aucun fichier d'opportunités trouvé")
                return
            
            latest_file = max(opportunity_files)
            logging.info(f"📞 Contact sur le fichier: {latest_file}")
            
            contacts_sent = self.contact_manager.process_opportunities(latest_file)
            print(f"📧 Contacts envoyés: {contacts_sent}")
            
        except Exception as e:
            logging.error(f"Erreur contact: {e}")
            raise

def main():
    """Fonction principale avec options"""
    try:
        bot = ResaleBot()
        
        # Vérification des arguments
        if len(sys.argv) > 1:
            mode = sys.argv[1].lower()
            
            if mode == 'analysis':
                bot.run_analysis_only()
            elif mode == 'contact':
                bot.run_contact_only()
            elif mode == 'full':
                bot.run_full_cycle()
            else:
                print("Usage: python resale_bot_main.py [analysis|contact|full]")
                print("  analysis: Analyse uniquement")
                print("  contact: Contact uniquement")
                print("  full: Cycle complet (défaut)")
        else:
            # Mode par défaut: cycle complet
            bot.run_full_cycle()
            
    except KeyboardInterrupt:
        print("\n⏹️ Arrêt demandé par l'utilisateur")
        logging.info("Arrêt demandé par l'utilisateur")
    except Exception as e:
        print(f"❌ Erreur fatale: {e}")
        logging.error(f"Erreur fatale: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()