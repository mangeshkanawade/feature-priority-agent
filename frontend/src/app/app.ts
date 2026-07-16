import { Component, inject, signal } from '@angular/core';
import { NavigationStart, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { connectionStateDotClasses } from './core/badges';
import { ClaudeStatusBanner } from './core/claude-status-banner';
import { ConfirmDialogHost } from './core/confirm-dialog-host';
import { ModalHost } from './core/modal-host';
import { ModalService } from './core/modal';
import { SystemStatusService } from './core/system-status';
import { ThemeService } from './core/theme';
import { About } from './features/about/about';
import { Help } from './features/help/help';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, ModalHost, ConfirmDialogHost, ClaudeStatusBanner],
  templateUrl: './app.html',
})
export class App {
  protected readonly themeService = inject(ThemeService);
  protected readonly modal = inject(ModalService);
  protected readonly systemStatus = inject(SystemStatusService);
  protected readonly connectionStateDotClasses = connectionStateDotClasses;

  protected readonly HelpContent = Help;
  protected readonly AboutContent = About;

  protected readonly mobileMenuOpen = signal(false);

  constructor() {
    // Close the mobile menu automatically on any navigation - otherwise it
    // stays open over the newly-routed page after tapping a nav link.
    inject(Router)
      .events.subscribe((event) => {
        if (event instanceof NavigationStart) {
          this.mobileMenuOpen.set(false);
        }
      });
  }

  toggleMobileMenu(): void {
    this.mobileMenuOpen.update((v) => !v);
  }

  closeMobileMenu(): void {
    this.mobileMenuOpen.set(false);
  }

  openHelp(): void {
    this.closeMobileMenu();
    this.modal.open(this.HelpContent, 'Help');
  }

  openAbout(): void {
    this.closeMobileMenu();
    this.modal.open(this.AboutContent, 'About this Agent');
  }
}
