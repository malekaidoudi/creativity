import { PrismaClient, Role, AppointmentStatus, PaymentMethod, DocumentCategory } from '@prisma/client';
import * as bcrypt from 'bcryptjs';

const prisma = new PrismaClient();

async function main() {
  console.log('Starting database seeding...');

  // 1. Clean up existing records in reverse dependency order
  console.log('Cleaning up existing database records...');
  await prisma.document.deleteMany();
  await prisma.payment.deleteMany();
  await prisma.evolution.deleteMany();
  await prisma.appointment.deleteMany();
  await prisma.patient.deleteMany();
  await prisma.user.deleteMany();
  await prisma.cabinet.deleteMany();

  console.log('Database cleaned. Creating new seed data...');

  // 2. Create Cabinet
  const cabinet = await prisma.cabinet.create({
    data: {
      name: 'Cabinet de Kinésithérapie Jasmine',
      address: 'Immeuble Jasmine, Bureau 102, Centre Urbain Nord, Tunis, Tunisie',
      logoUrl: 'https://storage.jasmine-kine.tn/assets/logo.png',
      phone: '+216 71 000 111',
      email: 'contact@jasmine-kine.tn',
      openingHours: {
        monday: '08:00-18:00',
        tuesday: '08:00-18:00',
        wednesday: '08:00-18:00',
        thursday: '08:00-18:00',
        friday: '08:00-18:00',
        saturday: '08:00-13:00',
        sunday: 'closed',
      },
      sessionTypes: [
        { name: 'Lombalgie - Rééducation active', duration: 45, price: 50.0 },
        { name: 'Entorse cheville - Proprioception', duration: 45, price: 50.0 },
      ],
    },
  });
  console.log(`Created Cabinet: ${cabinet.name} (${cabinet.id})`);

  // 3. Create Users (Practitioner & Secretary) with hashed passwords
  const saltRounds = 10;
  const passwordHash = await bcrypt.hash('Password123!', saltRounds);

  const practitioner = await prisma.user.create({
    data: {
      cabinetId: cabinet.id,
      email: 'anis@kine.tn',
      passwordHash,
      firstName: 'Anis',
      lastName: 'Ben Youssef',
      role: Role.PRATICIEN,
      isActive: true,
      mustChangePassword: false,
    },
  });
  console.log(`Created User: ${practitioner.firstName} ${practitioner.lastName} (Role: ${practitioner.role})`);

  const secretary = await prisma.user.create({
    data: {
      cabinetId: cabinet.id,
      email: 'cyrine@kine.tn',
      passwordHash,
      firstName: 'Cyrine',
      lastName: 'Chaabouni',
      role: Role.SECRETAIRE,
      isActive: true,
      mustChangePassword: false,
    },
  });
  console.log(`Created User: ${secretary.firstName} ${secretary.lastName} (Role: ${secretary.role})`);

  // 4. Create Patients (CNAM patient and standard patient)
  const patientCnam = await prisma.patient.create({
    data: {
      cabinetId: cabinet.id,
      firstName: 'Mohamed',
      lastName: 'Trabelsi',
      birthDate: new Date('1980-05-15'),
      phone: '+216 98 123 456',
      email: 'mohamed.trabelsi@email.tn',
      address: 'La Marsa, Tunis',
      profession: 'Enseignant',
      cnamNumber: '12345678-90',
      cnamFiliere: 'AP',
      cnamCeiling: 250.0,
      anamnesis: 'Lombalgie chronique depuis 2 ans suite à un effort de soulèvement.',
      initialEvaluation: {
        mobility: 'Réduite au niveau lombaire',
        painScale: 7,
      },
    },
  });
  console.log(`Created Patient: ${patientCnam.firstName} ${patientCnam.lastName} (CNAM)`);

  const patientStandard = await prisma.patient.create({
    data: {
      cabinetId: cabinet.id,
      firstName: 'Amel',
      lastName: 'Gharbi',
      birthDate: new Date('1992-10-22'),
      phone: '+216 22 987 654',
      email: 'amel.gharbi@email.tn',
      address: 'Ariana, Tunis',
      profession: 'Ingénieur',
      anamnesis: 'Entorse de la cheville droite grade II (il y a 3 semaines).',
      initialEvaluation: {
        mobility: 'Déficit flexion dorsale de 10 degrés',
        painScale: 5,
      },
    },
  });
  console.log(`Created Patient: ${patientStandard.firstName} ${patientStandard.lastName} (Standard)`);

  // 5. Create Appointments
  // Past completed appointment (3 days ago)
  const threeDaysAgo = new Date();
  threeDaysAgo.setDate(threeDaysAgo.getDate() - 3);
  const startTimePast = new Date(threeDaysAgo.setHours(9, 0, 0, 0));
  const endTimePast = new Date(threeDaysAgo.setHours(9, 45, 0, 0));

  const appointmentPast = await prisma.appointment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      practitionerId: practitioner.id,
      startTime: startTimePast,
      endTime: endTimePast,
      sessionType: 'Lombalgie - Rééducation active',
      status: AppointmentStatus.PRESENT,
      notes: 'Bonne progression. Séance bien tolérée.',
    },
  });
  console.log(`Created Past Appointment (${appointmentPast.id})`);

  // Scheduled appointment tomorrow
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const startTimeTomorrow = new Date(tomorrow.setHours(10, 0, 0, 0));
  const endTimeTomorrow = new Date(tomorrow.setHours(10, 45, 0, 0));

  const appointmentTomorrow = await prisma.appointment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      practitionerId: practitioner.id,
      startTime: startTimeTomorrow,
      endTime: endTimeTomorrow,
      sessionType: 'Lombalgie - Rééducation active',
      status: AppointmentStatus.SCHEDULED,
      notes: 'Deuxième séance de la semaine.',
    },
  });
  console.log(`Created Tomorrow's Appointment (${appointmentTomorrow.id})`);

  // Scheduled appointment tomorrow for standard patient
  const startTimeTomorrow2 = new Date(tomorrow.setHours(11, 30, 0, 0));
  const endTimeTomorrow2 = new Date(tomorrow.setHours(12, 15, 0, 0));

  const appointmentTomorrow2 = await prisma.appointment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientStandard.id,
      practitionerId: practitioner.id,
      startTime: startTimeTomorrow2,
      endTime: endTimeTomorrow2,
      sessionType: 'Entorse cheville - Proprioception',
      status: AppointmentStatus.SCHEDULED,
      notes: 'Première séance après plâtre/attelle.',
    },
  });
  console.log(`Created Tomorrow's Appointment for Standard Patient (${appointmentTomorrow2.id})`);

  // Recurring appointments sequence (e.g. next week Monday and next week Wednesday)
  const recurrenceGroupId = crypto.randomUUID();

  const nextMonday = new Date();
  // Adjust to next Monday
  nextMonday.setDate(nextMonday.getDate() + ((1 + 7 - nextMonday.getDay()) % 7 || 7));
  const startTimeMonday = new Date(nextMonday.setHours(9, 0, 0, 0));
  const endTimeMonday = new Date(nextMonday.setHours(9, 45, 0, 0));

  const recur1 = await prisma.appointment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      practitionerId: practitioner.id,
      startTime: startTimeMonday,
      endTime: endTimeMonday,
      sessionType: 'Lombalgie - Rééducation active',
      status: AppointmentStatus.SCHEDULED,
      recurrenceGroupId,
      notes: 'Séance récurrente - Lundi',
    },
  });

  const nextWednesday = new Date(nextMonday);
  nextWednesday.setDate(nextWednesday.getDate() + 2); // Monday to Wednesday
  const startTimeWednesday = new Date(nextWednesday.setHours(9, 0, 0, 0));
  const endTimeWednesday = new Date(nextWednesday.setHours(9, 45, 0, 0));

  const recur2 = await prisma.appointment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      practitionerId: practitioner.id,
      startTime: startTimeWednesday,
      endTime: endTimeWednesday,
      sessionType: 'Lombalgie - Rééducation active',
      status: AppointmentStatus.SCHEDULED,
      recurrenceGroupId,
      notes: 'Séance récurrente - Mercredi',
    },
  });
  console.log(`Created Recurring Appointments: Monday (${recur1.id}) and Wednesday (${recur2.id}) with Group ID ${recurrenceGroupId}`);

  // 6. Create Evolution note linked to the past appointment
  const evolution = await prisma.evolution.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      appointmentId: appointmentPast.id,
      practitionerId: practitioner.id,
      date: startTimePast,
      objectives: 'Renforcement des muscles stabilisateurs du tronc.',
      exercises: 'Gainage ventral 3x30s, pont fessier 3x12, étirements des ischio-jambiers.',
      painLevel: 3,
      notes: 'Douleur à 3/10 en début de séance, réduite à 1/10 après étirements.',
    },
  });
  console.log(`Created Evolution record (${evolution.id})`);

  // 7. Create multiple Payment records for better dashboard visualization
  const today = new Date();

  // Payment 1: Cheque (3 days ago)
  const payment1 = await prisma.payment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      appointmentId: appointmentPast.id,
      amount: 50.0,
      paymentMethod: PaymentMethod.CHEQUE,
      notes: 'Chèque n° 4567891 - Amen Bank',
      paymentDate: startTimePast,
    },
  });
  console.log(`Created Payment record 1 - Chèque (${payment1.id})`);

  // Payment 2: Cash (today)
  const payment2 = await prisma.payment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientStandard.id,
      amount: 45.0,
      paymentMethod: PaymentMethod.ESPECES,
      notes: 'Paiement espèces - Séance rééducation',
      paymentDate: today,
    },
  });
  console.log(`Created Payment record 2 - Espèces (${payment2.id})`);

  // Payment 3: CNAM (5 days ago)
  const fiveDaysAgo = new Date();
  fiveDaysAgo.setDate(fiveDaysAgo.getDate() - 5);
  const payment3 = await prisma.payment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      amount: 35.0,
      paymentMethod: PaymentMethod.CNAM,
      notes: 'Remboursement CNAM - Bordereau 2026-06-001',
      paymentDate: fiveDaysAgo,
    },
  });
  console.log(`Created Payment record 3 - CNAM (${payment3.id})`);

  // Payment 4: Cash (2 days ago)
  const twoDaysAgo = new Date();
  twoDaysAgo.setDate(twoDaysAgo.getDate() - 2);
  const payment4 = await prisma.payment.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientStandard.id,
      amount: 60.0,
      paymentMethod: PaymentMethod.ESPECES,
      notes: 'Paiement espèces - Bilan initial',
      paymentDate: twoDaysAgo,
    },
  });
  console.log(`Created Payment record 4 - Espèces (${payment4.id})`);

  // 8. Create Document uploaded by the practitioner
  const document = await prisma.document.create({
    data: {
      cabinetId: cabinet.id,
      patientId: patientCnam.id,
      fileName: 'Ordonnance_Trabelsi.pdf',
      fileType: 'application/pdf',
      fileUrl: 'https://storage.jasmine-kine.tn/documents/ordonnance_trabelsi.pdf',
      fileSize: 102400,
      category: DocumentCategory.ORDONNANCE,
      uploadedBy: practitioner.id,
    },
  });
  console.log(`Created Document record (${document.id})`);

  console.log('Database seeding completed successfully!');
}

main()
  .catch((e) => {
    console.error('Error seeding database:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
