#!/bin/bash
# Script de configuration du cron pour le bot de revente

echo "Configuration du bot de revente automatique..."

# Ajout de la tâche cron pour exécution toutes les heures
(crontab -l 2>/dev/null; echo "0 * * * * cd /home/ubuntu && /usr/bin/python3 /home/ubuntu/resale_bot_main.py full >> /home/ubuntu/cron.log 2>&1") | crontab -

echo "✅ Tâche cron configurée pour s'exécuter toutes les heures"
echo "📋 Logs disponibles dans: /home/ubuntu/cron.log"
echo "📊 Rapports générés dans: /home/ubuntu/rapport_opportunites_*.md"

# Vérification de la configuration
echo ""
echo "Configuration cron actuelle:"
crontab -l

echo ""
echo "🚀 Le bot est maintenant configuré et s'exécutera automatiquement toutes les heures!"
echo "📞 Pour tester immédiatement: python /home/ubuntu/resale_bot_main.py full"