// Reminder Scheduler - Chrome Alarms & Notifications Management
// This module handles ALL reminder scheduling and notification logic

import { StorageManager } from '../lib/storage.js';
import { APIClient } from '../lib/api-client.js';

const storage = new StorageManager();
const api = new APIClient();

class ReminderScheduler {
  constructor() {
    this.initialized = false;
    this.syncInterval = 15; // Sync every 15 minutes
  }

  async initialize() {
    if (this.initialized) return;

    console.log('🔔 ReminderScheduler initializing...');

    // Listen for alarm events
    chrome.alarms.onAlarm.addListener(this.handleAlarm.bind(this));

    // Listen for notification button clicks
    chrome.notifications.onButtonClicked.addListener(this.handleNotificationButtonClick.bind(this));

    // Listen for notification clicks (open extension)
    chrome.notifications.onClicked.addListener(this.handleNotificationClick.bind(this));

    // Sync reminders from server on startup
    await this.syncRemindersFromServer();

    // Set up periodic sync (every 15 minutes)
    chrome.alarms.create('sync_reminders', {
      periodInMinutes: this.syncInterval
    });

    this.initialized = true;
    console.log('✅ ReminderScheduler ready');
  }

  /**
   * Sync all scheduled reminders from server
   * Called on extension startup and periodically
   */
  async syncRemindersFromServer() {
    try {
      const user = await storage.get('user');
      if (!user?.token) {
        console.log('⚠️ No user logged in, skipping reminder sync');
        return;
      }

      console.log('📥 Syncing reminders from server...');

      // Fetch upcoming reminders (next 7 days)
      const reminders = await api.getReminders({
        status: 'scheduled',
        upcoming_only: true,
        limit: 100
      }, user.token);

      console.log(`📥 Fetched ${reminders.length} scheduled reminders`);

      // Clear all existing reminder alarms (keep sync_reminders)
      const existingAlarms = await chrome.alarms.getAll();
      for (const alarm of existingAlarms) {
        if (alarm.name.startsWith('reminder_')) {
          await chrome.alarms.clear(alarm.name);
        }
      }

      // Schedule each reminder
      let scheduledCount = 0;
      for (const reminder of reminders) {
        const success = await this.scheduleReminder(reminder);
        if (success) scheduledCount++;
      }

      // Store in local storage for quick access
      await storage.set('scheduled_reminders', reminders);

      console.log(`✅ Scheduled ${scheduledCount}/${reminders.length} reminders`);

    } catch (error) {
      console.error('❌ Failed to sync reminders:', error);
    }
  }

  /**
   * Schedule a single reminder as a Chrome alarm
   */
  async scheduleReminder(reminder) {
    const scheduledTime = new Date(reminder.scheduled_time).getTime();
    const now = Date.now();

    if (scheduledTime <= now) {
      console.log(`⏭️ Reminder ${reminder.id} is in the past, skipping`);
      return false;
    }

    const alarmName = reminder.alarm_name || `reminder_${reminder.id}`;

    try {
      await chrome.alarms.create(alarmName, {
        when: scheduledTime
      });

      const timeUntil = Math.round((scheduledTime - now) / 1000 / 60); // minutes
      console.log(`⏰ Scheduled: "${reminder.title}" in ${timeUntil} minutes (${new Date(scheduledTime).toLocaleString()})`);

      return true;
    } catch (error) {
      console.error(`❌ Failed to schedule reminder ${reminder.id}:`, error);
      return false;
    }
  }

  /**
   * Handle alarm firing
   */
  async handleAlarm(alarm) {
    console.log(`🔔 Alarm fired: ${alarm.name} at ${new Date().toLocaleTimeString()}`);

    // Handle periodic sync
    if (alarm.name === 'sync_reminders') {
      console.log('🔄 Periodic reminder sync triggered');
      await this.syncRemindersFromServer();
      return;
    }

    // Handle reminder alarms
    if (alarm.name.startsWith('reminder_')) {
      await this.triggerReminder(alarm.name);
    }
  }

  /**
   * Trigger a reminder notification
   */
  async triggerReminder(alarmName) {
    try {
      const reminders = await storage.get('scheduled_reminders') || [];
      const reminder = reminders.find(r =>
        (r.alarm_name || `reminder_${r.id}`) === alarmName
      );

      if (!reminder) {
        console.log(`⚠️ Reminder not found for alarm: ${alarmName}`);
        return;
      }

      console.log(`📬 Triggering reminder: "${reminder.title}"`);

      // Show Chrome notification
      await this.showNotification(reminder);

      // Update status on server
      await this.markReminderTriggered(reminder.id);

      // If repeating, server will create next occurrence
      if (reminder.repeat_type !== 'none') {
        // Re-sync after a short delay to get the new reminder
        setTimeout(() => this.syncRemindersFromServer(), 5000);
      }

      // Remove from local storage if not repeating
      if (reminder.repeat_type === 'none') {
        const updated = reminders.filter(r => r.id !== reminder.id);
        await storage.set('scheduled_reminders', updated);
      }

    } catch (error) {
      console.error('❌ Failed to trigger reminder:', error);
    }
  }

  /**
   * Show Chrome notification
   */
  async showNotification(reminder) {
    const notificationOptions = {
      type: 'basic',
      iconUrl: chrome.runtime.getURL('assets/icons/icon128.png'),
      title: reminder.is_most_important ? `⭐ VIP: ${reminder.title}` : reminder.title,
      message: reminder.message || 'Reminder notification',
      priority: reminder.is_most_important ? 2 : 1,
      requireInteraction: reminder.is_most_important, // VIP stays until dismissed
      buttons: [
        { title: '✓ Done' },
        { title: '⏰ Snooze 15min' }
      ]
    };

    const notificationId = `reminder_notification_${reminder.id}`;

    await chrome.notifications.create(notificationId, notificationOptions);

    console.log(`📢 Notification shown: ${notificationId}`);
  }

  /**
   * Mark reminder as triggered on server
   */
  async markReminderTriggered(reminderId) {
    try {
      const user = await storage.get('user');
      if (!user?.token) return;

      await api.completeReminder(reminderId, user.token);
      console.log(`✅ Marked reminder ${reminderId} as completed`);
    } catch (error) {
      console.error('❌ Failed to mark reminder as triggered:', error);
    }
  }

  /**
   * Handle notification button clicks
   */
  async handleNotificationButtonClick(notificationId, buttonIndex) {
    if (!notificationId.startsWith('reminder_notification_')) return;

    const reminderId = parseInt(notificationId.replace('reminder_notification_', ''));

    if (buttonIndex === 0) {
      // "Done" button
      await this.markReminderTriggered(reminderId);
      chrome.notifications.clear(notificationId);
      console.log(`✅ User marked reminder ${reminderId} as done`);
    } else if (buttonIndex === 1) {
      // "Snooze" button
      await this.snoozeReminder(reminderId, 15);
      chrome.notifications.clear(notificationId);
      console.log(`⏰ User snoozed reminder ${reminderId} for 15 minutes`);
    }
  }

  /**
   * Handle notification clicks (open extension popup)
   */
  async handleNotificationClick(notificationId) {
    if (notificationId.startsWith('reminder_notification_')) {
      // Open extension popup
      chrome.action.openPopup();
    }
  }

  /**
   * Snooze a reminder
   */
  async snoozeReminder(reminderId, minutes) {
    try {
      const user = await storage.get('user');
      if (!user?.token) return;

      await api.snoozeReminder(reminderId, { minutes }, user.token);
      console.log(`⏰ Snoozed reminder ${reminderId} for ${minutes} minutes`);

      // Re-sync to get updated reminder
      await this.syncRemindersFromServer();
    } catch (error) {
      console.error('❌ Failed to snooze reminder:', error);
    }
  }

  /**
   * Force sync (called when user creates/updates/deletes reminder)
   */
  async forceSync() {
    console.log('🔄 Force syncing reminders...');
    await this.syncRemindersFromServer();
  }
}

// Export singleton instance
export const reminderScheduler = new ReminderScheduler();
