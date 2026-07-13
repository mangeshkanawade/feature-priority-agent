import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from './core/auth';
import { connectionStateDotClasses } from './core/badges';
import { ConfirmDialogHost } from './core/confirm-dialog-host';
import { ModalHost } from './core/modal-host';
import { ModalService } from './core/modal';
import { SystemStatusService } from './core/system-status';
import { ThemeService } from './core/theme';
import { About } from './features/about/about';
import { Help } from './features/help/help';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, ModalHost, ConfirmDialogHost],
  templateUrl: './app.html',
})
export class App {
  protected readonly themeService = inject(ThemeService);
  protected readonly authService = inject(AuthService);
  protected readonly modal = inject(ModalService);
  protected readonly systemStatus = inject(SystemStatusService);
  protected readonly connectionStateDotClasses = connectionStateDotClasses;

  protected readonly HelpContent = Help;
  protected readonly AboutContent = About;

  openHelp(): void {
    this.modal.open(this.HelpContent, 'Help');
  }

  openAbout(): void {
    this.modal.open(this.AboutContent, 'About this Agent');
  }
}
